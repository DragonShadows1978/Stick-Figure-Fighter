"""Run PS1 directly from the worktree root under DISPLAY=:2."""
import argparse
import collections
import hashlib
import json
from enum import Enum
import os
from pathlib import Path
import random
import sys
import time
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from game_engine import CONFIG, GameLoop, create_game, get_action_from_index, get_observation
import main
from input_system import KeySym
from screen import Screen, close_game

PS1 = ROOT / 'artifacts' / 'ps1'
SEED = 20261213
N = 3600
CHARACTERS = ('RUSH', 'ZONE')
POLICIES = [Path('checkpoints/char_variety') / (c.lower() + '_policy.npz') for c in CHARACTERS]


def save(path, data):
    with path.open('x') as f:
        json.dump(data, f, allow_nan=False, indent=2)
        f.write('\n')


def digest(data):
    return hashlib.sha256(data).hexdigest()


# Prior art: SFF policy.py and evaluate.py (2026), PyTorch (Paszke et al. 2019).
# Two ReLUs, categorical policy and critic from SFF. PS1 reads the pinned ZIP tensor layout via NumPy.
# Unverified — lead to check: "PyTorch ZIP64 serialization state_dict", "Paszke 2019 PyTorch".
class Policy:
    def __init__(self, path):
        shapes = [(256, 21), (256,), (256, 256), (256,), (10, 256), (10,), (1, 256), (1,)]
        with zipfile.ZipFile(path) as z:
            prefix = z.namelist()[0].rsplit('/', 1)[0] + '/'
            assert digest(z.read(prefix + 'data.pkl')) == 'a579c9f9654310e7d1f21f9d4b20f65783fafeebe3f4050fb6f4966d5c0a6de5'
            assert z.read(prefix + 'byteorder') == b'little'
            self.tensors = [np.frombuffer(z.read(prefix + 'data/' + str(i)), '<f4').reshape(s)
                            for i, s in enumerate(shapes)]
            assert all(np.isfinite(t).all() for t in self.tensors)

    def action(self, obs, rng):
        w1, b1, w2, b2, wp, bp, wv, bv = self.tensors
        h = np.maximum(w1 @ obs + b1, 0)
        h = np.maximum(w2 @ h + b2, 0)
        logits = wp @ h + bp
        value = float((wv @ h + bv)[0])
        assert np.isfinite(value)
        p = np.exp(logits - logits.max())
        p = np.clip(p / p.sum(), 1e-8, 1)
        return int(rng.choice(10, p=p / p.sum()))


def state():
    return create_game('battlefield', *CHARACTERS)


def checkpoints(out):
    paths = sorted(Path('checkpoints').rglob('*.npz'))
    rows = []
    for path in paths:
        agent = Policy(path)
        game = state()
        loop = GameLoop(game, headless=True)
        rng = np.random.RandomState(SEED)
        actions = []
        for _ in range(120):
            pair = [agent.action(get_observation(game, i), rng) for i in range(2)]
            actions.append(pair)
            for f, act in zip(game.fighters, pair):
                f.input = get_action_from_index(act)
            if not loop.step():
                break
        assert actions and game.frame > 0
        rows.append(dict(path=str(path), sha256=digest(path.read_bytes()), ticks=len(actions),
                         frame=game.frame, action_sha256=digest(bytes(a for pair in actions for a in pair)),
                         final_positions=[f.position.to_tuple() for f in game.fighters]))
        print('played', path, 'ticks', len(actions))
    assert len(rows) == 49
    save(out / 'checkpoints.json', rows)
    print('checkpoints', len(rows), 'ticks', sum(r['ticks'] for r in rows))


class Match:
    def __init__(self, loop):
        self.loop = loop
        self.advance = loop.step
        self.rng = np.random.RandomState(SEED)
        self.agents = [Policy(p) for p in POLICIES]
        self.actions = bytearray()
        self.boundaries = []
        self.states = collections.Counter()
        self.ticks = 0

    def step(self):
        if self.loop.state.match_over:
            self.boundaries.append(self.ticks)
            self.loop.state = state()
        game = self.loop.state
        for i, agent in enumerate(self.agents):
            act = agent.action(get_observation(game, i), self.rng)
            self.actions.append(act)
            game.fighters[i].input = get_action_from_index(act)
        self.advance()
        self.ticks += 1
        self.states.update(f.state.name for f in game.fighters)
        return game

    def metadata(self):
        return dict(seed=SEED, fighters=CHARACTERS, weights=list(map(str, POLICIES)),
                    stage=self.loop.state.stage.name, ticks=self.ticks, rematches_after=self.boundaries,
                    states=self.states, actions_sha256=digest(self.actions[:2*N]))


# Prior art: NIST FIPS 180-4 (2015), SHA-256. PS1 serializes both fighters and the game clock per step.
# Unverified — lead to check: "FIPS 180-4 secure hash standard".
def encode(obj):
    if isinstance(obj, Enum):
        return obj.__class__.__name__ + '.' + obj.name
    if isinstance(obj, np.generic):
        return obj.item()
    return {k: v for k, v in vars(obj).items() if k != '_attack_data'}


def trace(out):
    match = Match(GameLoop(state(), headless=True))
    hashes = []
    with (out / 'trace.jsonl').open('x') as f:
        for tick in range(1, N + 1):
            game = match.step()
            row = dict(tick=tick, frame=game.frame, fighters=game.fighters,
                       projectiles=game.projectiles, freeze=game.hit_freeze_frames,
                       winner=game.winner, over=game.match_over, combos=game.combo_counts,
                       time_remaining=game.time_remaining)
            data = json.dumps(row, default=encode, allow_nan=False, sort_keys=True, separators=(',', ':'))
            hashes.append(digest(data.encode()))
            f.write(data + '\n')
    sha = digest(b''.join(map(bytes.fromhex, hashes)))
    report = dict(**match.metadata(), trace_sha256=sha)
    print(report)
    save(out / 'trace.json', dict(**report, per_tick_sha256=hashes))
    if out != PS1 / 'baseline':
        base = json.loads((PS1 / 'baseline/trace.json').read_text())
        identical = sum(a == b for a, b in zip(base['per_tick_sha256'], hashes))
        print('S2 equal ticks', identical, 'of', N)
        assert identical == N and sha == base['trace_sha256']


def launch():
    game = main.StickFighterGame(display_name=':2', skip_menus=True,
                                p1_character=CHARACTERS[0], p2_character=CHARACTERS[1])
    game.mode = main.GameMode.MATCH
    assert (game.renderer.width, game.renderer.height, CONFIG.target_fps) == (1280, 720, 60)
    return game


# Prior art: Hyndman & Fan (1996), type 7. PS1 uses linear quantiles and the order's per-run count.
# Unverified — lead to check: "sample quantiles statistical packages type 7".
def score(intervals):
    a = np.array(intervals, dtype=np.float64)
    assert a.shape == (N,) and np.isfinite(a).all() and (a > 0).all()
    p50, p99 = map(float, np.percentile(a, (50, 99), method='linear'))
    count = int(np.count_nonzero(a > 33.3))
    return dict(frames=len(intervals), p50_ms=p50, p99_ms=p99, over_33_3_ms=count,
                share_over_33_3_ms=count/N, elapsed_s=float(a.sum()/1000),
                pass_p50=15.7 <= p50 <= 17.7, pass_p99=p99 <= 20,
                pass_share=count <= 36, passed=15.7 <= p50 <= 17.7 and p99 <= 20 and count <= 36)


def check(path):
    record = json.loads(path.read_text())
    result = score(record['intervals_ms'])
    print('read', path)
    print('frame-count', result['frames'])
    print('over-33.3 ms', result['over_33_3_ms'], '/', N, 'share', result['share_over_33_3_ms'])
    print('p50 ms', result['p50_ms'], 'p99 ms', result['p99_ms'])
    print('S1', 'PASS' if result['passed'] else 'RED')
    return result['passed']


def mutant(path):
    original = json.loads(path.read_text())['intervals_ms']
    assert score(original)['passed']
    slowed = original.copy()
    indexes = [i for i, ms in enumerate(original) if ms <= 33.3][:37]
    for i in indexes:
        slowed[i] = 34.0
    assert sum(x != y for x, y in zip(original, slowed)) == 37
    dest = path.with_name('replay37.json')
    save(dest, dict(source=str(path.relative_to(ROOT)), altered_zero_based=indexes, intervals_ms=slowed))
    print('mutated 37 intervals in', dest)


# Prior art: Xlib MIT (1987) XSync. PS1 measures after the actual flip and retains all successive intervals.
# Unverified — lead to check: "XSync waits server processed requests".
def pace(out):
    display = Screen()
    game = launch()
    loop = game.game_loop
    match = Match(loop)
    r = game.renderer
    flip = r.flip
    stamps, ticks = [], []

    def timed():
        flip()
        display.sync(r)
        stamps.append(time.perf_counter_ns())
        ticks.append(match.ticks)

    def step():
        game.game_state = match.step()
        return True

    r.flip = timed
    loop.step = step
    try:
        game.run(max_frames=N + 1)
        assert match.ticks == N + 1 and set(ticks) == set(range(1, N+2))
        last = dict(zip(ticks, stamps))
        all_ns = np.diff(stamps[ticks.count(1)-1:])
        assert len(all_ns) % N == 0
        end_ms = (np.diff(list(last.values())) / 1e6).tolist()
        print('tick-end diagnostics', score(end_ms))
        meta = dict(**match.metadata(), transport=display.kind, resolution=[r.width, r.height],
                    target_fps=CONFIG.target_fps, sprites=r.use_sprites, clock='perf_counter_ns')
        print(meta)
        save(out / 'presents.json', dict(**meta, timestamps_ns=stamps, tick_numbers=ticks,
                                        tick_end_intervals_ms=end_ms, tick_end_stats=score(end_ms)))
        results = []
        for i in range(0, len(all_ns), N):
            times = (all_ns[i:i+N] / 1e6).tolist()
            path = out / ('pacing.json' if not i else f'pacing_{i//N+1}.json')
            save(path, dict(**meta, offset=i, **score(times), intervals_ms=times))
            results.append(check(path))
        return all(results)
    finally:
        close_game(game)
        display.close()


def inputs(out):
    display = Screen()
    game = launch()
    rows = []
    try:
        for pid, key, effect in [(0, 'd', 'right'), (0, 'Space', 'jump'), (0, 'j', 'attack'),
                                (0, 'k', 'special'), (0, 'l', 'shield'), (1, 'Left', 'left'),
                                (1, 'Return', 'jump'), (1, 'KP_1', 'attack')]:
            game._start_match_from_args()
            game.mode = main.GameMode.MATCH
            game.frame_count = 0
            game.run(max_frames=1)
            f = game.game_state.fighters[pid]
            x, y = f.position.to_tuple()
            frame = game.game_state.frame
            polls = display.keys.polls
            display.keys.held = {getattr(KeySym, key)}
            observed = []
            acted = None
            for tick in range(1, 4):
                game.run(max_frames=game.frame_count+1)
                dx, dy = f.position.x - x, f.position.y - y
                observed.append(dict(frame=game.game_state.frame, state=f.state.name,
                                     dx=dx, dy=dy, input=getattr(f.input, effect)))
                effects = dict(right=dx > 0, left=dx < 0, jump=dy < 0,
                               attack=f.state.name == 'ATTACKING', special=f.state.name == 'SPECIAL',
                               shield=f.state.name == 'SHIELDING')
                if acted is None and effects[effect]:
                    acted = tick
            display.keys.held.clear()
            rows.append(dict(pid=pid, key=key, press_after_frame=frame, action_tick=acted,
                             polls=display.keys.polls-polls, observed=observed))
        passed = sum(r['action_tick'] == 1 for r in rows)
        save(out / 'input.json', dict(transport=display.kind, injection='XQueryKeymap',
                                      next_tick=passed, total=len(rows), cases=rows))
        print('S4 next tick', passed, '/', len(rows), 'keys', [r['action_tick'] for r in rows])
        return passed == len(rows)
    finally:
        close_game(game)
        display.close()


def prepare():
    assert Path.cwd() == ROOT and os.environ['DISPLAY'] == ':2'
    random.seed(SEED)
    np.random.seed(SEED)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('pace', 'trace', 'inputs', 'checkpoints', 'mutant', 'check'))
    parser.add_argument('path', type=Path)
    args = parser.parse_args()
    prepare()
    path = args.path.resolve()
    assert path.is_relative_to(PS1)
    if args.mode not in ('mutant', 'check'):
        path.mkdir(exist_ok=True, parents=True)
    result = globals()[args.mode](path)
    if result is False:
        sys.exit(1)
