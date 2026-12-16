"""PS5_PT_A1 CPU recipe and timing receipts."""
from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import sys
from sys import monitoring
from time import perf_counter

from common import CHARACTERS, PS5, ROOT, digest, folder, hashes, load, save
from match import SOURCE, ge, seed_all
import evaluate
import torch
import train_character_variety as recipe

OUT = PS5 / 't1_training/a1'
DEST = Path('checkpoints/char_variety_ps5')
BAR = PS5 / 't2_shipped_fixed.json'
SEEDS = dict(zip(CHARACTERS, range(2026121401, 2026121405), strict=True))
PROBE_SEED = 2026121400
GAMES = 400
LIMIT = 10800
CONFIG = recipe.TrainingConfig()


def utc():
    return datetime.now(timezone.utc).isoformat()


# Prior art — Shannon (PEP 669, 2022), PSF Python 3.12 (2023), SFF train_character_variety (2026).
# A1 adds per-stream episode and PPO receipts. Unverified — lead to check "PEP 669 sys.monitoring".
class Observer:
    def __init__(self, log):
        self.log = log
        tool = monitoring.PROFILER_ID
        monitoring.use_tool_id(tool, 'PS5_PT_A1')
        start, stop = monitoring.events.PY_START, monitoring.events.PY_RETURN
        monitoring.register_callback(tool, start, self.begin)
        monitoring.register_callback(tool, stop, self.end)
        for fn in (recipe.collect_episode, recipe.PPOTrainer.update):
            monitoring.set_local_events(tool, fn.__code__, start | stop)

    def reset(self, name, seed):
        self.name, self.seed = name, seed
        self.games = self.wins = self.frames = self.updates = 0
        self.first = None
        seed_all(seed)
        torch.random.default_generator.manual_seed(seed)

    def begin(self, code, offset):
        self.start = perf_counter()
        if self.first is None:
            self.first = self.start

    def end(self, code, offset, result):
        self.last = perf_counter()
        args = sys._getframe(1).f_locals
        if code is recipe.collect_episode.__code__:
            episode, won = result
            assert args['character'] == self.name and args['opp_character'] == 'FLEX'
            assert type(args['opponent']) is evaluate.RandomPolicy and args['policy']._device == 'cpu'
            assert 0 < len(episode) <= 10800 and episode.transitions[-1].done
            self.games += 1
            self.frames += len(episode)
            self.wins += int(won)
            data = dict(event='game', frames=len(episode), won=bool(won), winner=args['game'].winner,
                        stocks=[f.stocks for f in args['game'].fighters])
        else:
            trainer = args['self']
            assert trainer.device == 'cpu' and trainer.config == CONFIG
            assert trainer.total_steps == self.frames and result['episodes'] == CONFIG.games_per_iteration
            self.updates += 1
            assert trainer.update_count == self.updates and self.games == self.updates * CONFIG.games_per_iteration
            data = dict(event='update', update=self.updates, transitions=result['transitions'],
                        mean_reward=float(result['mean_reward']), entropy=float(result['entropy']))
            print(self.name, 'game', self.games, 'update', self.updates, 'steps', self.frames,
                  'elapsed', self.last - self.first, flush=True)
        data.update(character=self.name, seed=self.seed, game=self.games, seconds=self.last - self.start,
                    stream_seconds=self.last - self.first, torch_threads=torch.get_num_threads())
        print(json.dumps(data, allow_nan=False), file=self.log, flush=True)

    def totals(self):
        return dict(character=self.name, seed=self.seed, games=self.games, wins=self.wins,
                    updates=self.updates, frames=self.frames, batch_wall_seconds=self.last - self.first)


# Prior art — SFF train_character_variety.py and PS5_PT registration (2026), Schulman et al.
# (2016, 2017) GAE and PPO, Kingma and Ba (2015) Adam. A1 times one unsaved batch.
# Unverified — lead to check "Generalized Advantage Estimation PPO Adam".
def probe(observer):
    start = perf_counter()
    observer.reset('FLEX', PROBE_SEED)
    policy = recipe.PolicyNetwork(obs_size=ge.OBSERVATION_SIZE, action_size=ge.ACTION_SPACE_SIZE).to('cpu')
    trainer = recipe.PPOTrainer(policy, CONFIG, device='cpu')
    opponent = recipe.RandomPolicy()
    batch = [recipe.collect_episode(policy, opponent, 'FLEX', 'FLEX')[0] for _ in range(CONFIG.games_per_iteration)]
    trainer.update(batch)
    assert observer.games == 10 and observer.updates == 1 and not DEST.exists()
    per_game = (observer.last - observer.first) / observer.games
    projected = per_game * GAMES * len(CHARACTERS)
    return dict(**observer.totals(), setup_seconds=observer.first - start, seconds_per_game=per_game,
                projected_seconds=projected, full_cap_seconds=projected * (10800 * observer.games / observer.frames),
                budget_seconds=LIMIT, within_budget=projected <= LIMIT, saved=False)


# Prior art — SFF train_character and PolicyNetwork.save (2026), Paszke et al. (2019) PyTorch,
# Harris et al. (2020) NumPy, NIST (2015) FIPS 180-4. A1 isolates saves and checks reloaded tensors.
# Unverified — lead to check "PyTorch state_dict weights_only NumPy array programming SHA-256".
def train(observer, inputs):
    timing = load(OUT / 'probe.json')
    assert timing['inputs'] == inputs and timing['result']['within_budget']
    assert timing['result']['projected_seconds'] <= LIMIT and not DEST.exists()
    DEST.mkdir()
    results = {}
    start = perf_counter()
    for name, seed in SEEDS.items():
        arm_start = perf_counter()
        observer.reset(name, seed)
        policy, rate = recipe.train_character(name, num_games=GAMES, device='cpu')
        elapsed = perf_counter() - arm_start
        assert observer.games == 400 and observer.updates == 40 and observer.wins / GAMES == rate
        path = DEST / (name.lower() + '_policy.npz')
        with path.open('xb') as file:
            policy.save(file)
        check = torch.load(path, map_location='cpu', weights_only=True)
        assert len(check) == 8 and check.keys() == policy.state_dict().keys()
        for key, tensor in policy.state_dict().items():
            assert tensor.device.type == 'cpu' and torch.isfinite(tensor).all() and torch.equal(tensor, check[key])
        results[name] = dict(**observer.totals(), wall_seconds=elapsed, win_rate=rate, path=str(path),
                             sha256=digest(path.read_bytes()), tensors_checked=len(check))
        save(OUT / (name.lower() + '.json'), results[name])
        print(json.dumps(results[name]), flush=True)
    return dict(characters=results, training_wall_seconds=perf_counter() - start,
                games=sum(r['games'] for r in results.values()), updates=sum(r['updates'] for r in results.values()))


def main(mode):
    assert mode in ('probe', 'train') and folder(OUT) == OUT and SOURCE == ROOT
    assert Path(recipe.__file__).resolve() == ROOT / 'train_character_variety.py'
    assert recipe.create_game is ge.create_game and recipe.GameLoop is ge.GameLoop
    assert recipe.RandomPolicy is evaluate.RandomPolicy and BAR.read_bytes() == (PS5/'a1/shipped/t2_vs_random.json').read_bytes()
    assert os.environ['OMP_NUM_THREADS'] == '4' and not DEST.exists()
    torch.set_num_threads(4)
    assert torch.get_num_threads() == 4 and torch.empty(1).device.type == 'cpu'
    inputs = hashes([Path(__file__).resolve(), BAR, PS5/'a1/REGISTRATION.md', PS5/'REGISTRATION.md'] +
                    [ROOT / (module + '.py') for module in ('train_character_variety', 'game_engine', 'characters',
                                                           'policy', 'trainer', 'experience', 'evaluate', 'tensor_gpu')])
    meta = dict(mode=mode, start_utc=utc(), command=shlex.join(['python3', '-u', *sys.argv]), inputs=inputs,
                seeds=SEEDS if mode == 'train' else {'FLEX': PROBE_SEED}, config=asdict(CONFIG),
                device='cpu', omp_num_threads=int(os.environ['OMP_NUM_THREADS']), torch_threads=torch.get_num_threads(),
                torch_version=torch.__version__, opponent='evaluate.RandomPolicy', opponent_character='FLEX',
                stage='battlefield', stocks=3, max_frames=10800, rng='Python, NumPy, CPU torch continuous per character')
    save(OUT / (mode + '_start.json'), meta)
    print(json.dumps(meta), flush=True)
    with (OUT / (mode + '.jsonl')).open('x') as log:
        observer = Observer(log)
        result = probe(observer) if mode == 'probe' else train(observer, inputs)
    save(OUT / (mode + '.json'), dict(**meta, end_utc=utc(), result=result))
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
