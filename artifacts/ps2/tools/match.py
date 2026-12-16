"""Seeded evaluation, ordered trace hashes and present timing."""
from collections import Counter
from enum import Enum
import json
from pathlib import Path
import sys
import time
import zipfile

import numpy as np

from runtime import BASE, ROOT, ROSTER, SEED, SIZE, TICKS, digest, launch, load, mode, save, setup
from game_engine import GameLoop, create_game, get_action_from_index, get_observation

WEIGHTS = tuple(Path('checkpoints/char_variety') / (name.lower() + '_policy.npz') for name in ROSTER)
PS1_MATCH = load(ROOT / 'artifacts/ps1/final/trace.json')


# Prior art — SFF policy.py, evaluate.py and PS1 seeded sampling (2026), PyTorch (Paszke et al. 2019),
# NumPy (Harris et al. 2020). PS2 binds the observed eight tensors and steps the in-tree game.
# Unverified — lead to check "PyTorch ZIP serialization state_dict", "Harris NumPy array programming".
class Actor:
    def __init__(self, path):
        with zipfile.ZipFile(path) as model:
            folder = next(k[:-8] for k in model.namelist() if k.endswith('/data.pkl'))
            assert digest(model.read(folder + 'data.pkl')) == 'a579c9f9654310e7d1f21f9d4b20f65783fafeebe3f4050fb6f4966d5c0a6de5'
            assert model.read(folder + 'byteorder') == b'little'

            def layer(i, outputs, inputs):
                weight, bias = (np.frombuffer(model.read(f'{folder}data/{j}'), '<f4') for j in (i, i+1))
                assert np.isfinite(weight).all() and np.isfinite(bias).all()
                return weight.reshape(outputs, inputs), bias.reshape(outputs)

            self.trunk = (layer(0, 256, 21), layer(2, 256, 256))
            self.logits = layer(4, 10, 256)
            self.value = layer(6, 1, 256)

    def choose(self, features, random):
        for w, b in self.trunk:
            features = np.maximum(w @ features + b, 0)
        assert np.isfinite(self.value[0] @ features + self.value[1]).all()
        scores = self.logits[0] @ features + self.logits[1]
        prob = np.exp(scores - scores.max())
        prob = (prob / prob.sum()).clip(1e-8, 1)
        return int(random.choice(10, p=prob / prob.sum()))


def fresh():
    return create_game('battlefield', *ROSTER)


class Driver:
    def __init__(self, loop, paths=WEIGHTS):
        self.loop = loop
        self.tick = loop.step
        self.agents = [Actor(path) for path in paths]
        self.stream = np.random.RandomState(SEED)
        self.actions = bytearray()
        self.states = Counter()
        self.restarts = []

    def advance(self):
        if self.loop.state.match_over:
            self.restarts.append(len(self.actions) // 2)
            self.loop.state = fresh()
        s = self.loop.state
        for i, agent in enumerate(self.agents):
            action = agent.choose(get_observation(s, i), self.stream)
            self.actions.append(action)
            s.fighters[i].input = get_action_from_index(action)
        self.tick()
        self.states.update(f.state.name for f in s.fighters)
        return s

    def attach(self, game):
        def advance_match():
            game.game_state = self.advance()
            return True
        game.game_loop.step = advance_match

    def record(self):
        return dict(seed=SEED, fighters=ROSTER, weights=[str(w) for w in WEIGHTS],
                    stage=self.loop.state.stage.name, ticks=len(self.actions)//2,
                    actions_sha256=digest(self.actions[:TICKS*2]), states=self.states,
                    rematches_after=self.restarts)


def checkpoints(out):
    rows = []
    for path in sorted(Path('checkpoints').rglob('*.npz')):
        print('Loading', path, flush=True)
        case = Driver(GameLoop(fresh(), headless=True), (path, path))
        for _ in range(120):
            state = case.advance()
        assert state.frame and len(case.actions) == 240
        rows.append(dict(path=str(path), sha256=digest(path.read_bytes()), ticks=len(case.actions)//2,
                         frame=state.frame, actions_sha256=digest(case.actions),
                         positions=[list(f.position.to_tuple()) for f in state.fighters]))
    save(out / 'checkpoints.json', rows)
    print('CHECKPOINTS', len(rows), 'played, ticks', sum(r['ticks'] for r in rows))
    assert len(rows) == 49
    if out != BASE:
        assert rows == load(BASE / 'checkpoints.json')


# Prior art — SFF PS1 (2026) trace fields, NIST FIPS 180-4 (2015) SHA-256.
# PS2 reproduces the serialization and binds the comparison to its own BASE run.
# Unverified — lead to check "FIPS 180-4 SHA-256".
def encode(obj):
    if isinstance(obj, Enum):
        return type(obj).__name__ + '.' + obj.name
    if isinstance(obj, np.generic):
        return obj.item()
    return {key: val for key, val in vars(obj).items() if key != '_attack_data'}


def trace(out):
    run = Driver(GameLoop(fresh(), headless=True))
    seq = []
    with (out / 'trace.jsonl').open('xb') as file:
        for tick in range(1, TICKS+1):
            s = run.advance()
            record = {'tick': tick, 'frame': s.frame, 'fighters': s.fighters, 'projectiles': s.projectiles,
                      'freeze': s.hit_freeze_frames, 'winner': s.winner, 'over': s.match_over,
                      'combos': s.combo_counts, 'time_remaining': s.time_remaining}
            row = json.dumps(record, default=encode, separators=(',', ':'), sort_keys=True, allow_nan=False).encode()
            file.write(row + b'\n')
            seq.append(digest(row))
    whole = digest(bytes.fromhex(''.join(seq)))
    receipt = dict(run.record(), trace_sha256=whole, ps1_equal=whole == PS1_MATCH['trace_sha256'])
    if out != BASE:
        base = load(BASE / 'trace.json')
        same = sum(x == y for x, y in zip(base['per_tick_sha256'], seq, strict=True))
        receipt.update(equal_ticks=same, passed=(same == TICKS and whole == base['trace_sha256']))
    print('R3', receipt)
    save(out / 'trace.json', dict(receipt, per_tick_sha256=seq))
    assert receipt['actions_sha256'] == PS1_MATCH['actions_sha256']
    return receipt.get('passed', True)


# Prior art — Hyndman & Fan (1996) linear type 7 quantiles, PS2 order L104 (2026) event budget.
# PS2 scores each completed run independently. Unverified — lead to check "Hyndman Fan type 7 quantiles".
def timing(ms):
    values = np.asarray(ms)
    assert values.shape == (TICKS,) and np.isfinite(values).all() and (values > 0).all()
    p50, p99 = np.percentile(values, (50, 99), method='linear').tolist()
    over = int((values > 33.3).sum())
    return dict(frames=len(ms), p50_ms=p50, p99_ms=p99, over_33_3_ms=over,
                share_over_33_3_ms=over / TICKS, elapsed_s=sum(ms)/1000,
                passed=15.7 <= p50 <= 17.7 and p99 <= 20 and over <= 36)


# Prior art — Xlib MIT (1987) XSync and SFF PS1 (2026) post-copy timestamps.
# PS2 binds each stamp to a simulation tick. Unverified — lead to check "Xlib XSync".
def pace(out):
    with launch() as (game, screen):
        driver = Driver(game.game_loop)
        driver.attach(game)
        r = game.renderer
        stamps, frames = [], []
        flip = r.flip

        def stamp():
            flip()
            screen.sync(r)
            stamps.append(time.perf_counter_ns())
            frames.append(len(driver.actions)//2)

        r.flip = stamp
        game.run(max_frames=TICKS+1)
        info = dict(driver.record(), transport=screen.kind, resolution=SIZE, target_fps=60,
                    renderer=mode(r), clock='perf_counter_ns')
        save(out / 'presents.json', dict(info, tick_numbers=frames, timestamps_ns=stamps))
        assert frames == list(range(1, TICKS+2))
        ms = [(b-a)/1e6 for a, b in zip(stamps, stamps[1:])]
        result = timing(ms)
        save(out / 'pacing.json', dict(info, **result, intervals_ms=ms))
        print(info)
        print('D3', 'PASS' if result['passed'] else 'RED', result)
        assert info['actions_sha256'] == PS1_MATCH['actions_sha256']
        return result['passed']


def replay(out):
    source = out / 'pacing.json'
    ms = load(source)['intervals_ms']
    changed = [idx for idx, value in enumerate(ms) if value <= 33.3][:37]
    assert len(changed) == 37
    for idx in changed:
        ms[idx] = 34.0
    name = out / 'replay37.json'
    save(name, dict(source_sha256=digest(source.read_bytes()), changed_indices=changed,
                    intervals_ms=ms, **timing(ms)))
    reread = load(name)['intervals_ms']
    old = load(source)['intervals_ms']
    assert sum(a != b for a, b in zip(reread, old, strict=True)) == 37
    result = timing(reread)
    print('D3 replay37', 'PASS' if result['passed'] else 'RED', result)
    return not result['passed'] and result['over_33_3_ms'] == timing(old)['over_33_3_ms'] + 37


if __name__ == '__main__':
    run_task = dict(checkpoints=checkpoints, trace=trace, pace=pace, replay=replay)[sys.argv[1]]
    if run_task(setup(sys.argv[2])) is False:
        sys.exit(1)
