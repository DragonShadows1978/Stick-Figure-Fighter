"""PS4 seeded matches and checkpoint census."""
from collections import Counter
import os
from pathlib import Path
import random
import sys
import zipfile

import numpy as np

from common import BASE, PIN, ROOT, ROSTER, SEEDS, WEIGHTS, digest, folder, save

SOURCE = PIN if os.environ.get('PS4_PIN') == '1' else ROOT
sys.path.insert(0, str(SOURCE))
import game_engine as ge
import characters

for module in (ge, characters):
    assert Path(module.__file__).resolve().parent == SOURCE


def sources():
    files = [Path(m.__file__) for m in (ge, characters)]
    return {str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in files}


# Prior art — SFF PS3 match.Actor (2026), PyTorch (Paszke et al. 2019), NumPy (Harris et al. 2020).
# PS4 uses the same eight tensors and sampler across all seeds and 600-step games.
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


# Prior art — SFF PS3 match.Driver (2026). PS4 adds per-seed and floor-start arms.
def fresh(floor=False):
    state = ge.create_game('battlefield', *ROSTER)
    assert state.stage.name == 'Battlefield' and tuple(f.stats.name for f in state.fighters) == ROSTER
    assert state.stage.main_platform.surface_y - ge.FOOT_OFFSET == 510
    if floor:
        for fighter in state.fighters:
            fighter.position.y = 510.0
    return state


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)


class Driver:
    def __init__(self, loop, seed, paths=WEIGHTS, floor=False):
        self.loop = loop
        self.tick = loop.step
        self.paths = paths
        self.seed = seed
        self.floor = floor
        self.agents = [Actor(path) for path in paths]
        self.stream = np.random.RandomState(seed)
        self.actions = bytearray()
        self.states = Counter()
        self.restarts = []

    def advance(self):
        if self.loop.state.match_over:
            self.restarts.append(len(self.actions) // 2)
            self.loop.state = fresh(self.floor)
        s = self.loop.state
        assert not s.paused and not s.match_over and len(s.fighters) == 2
        for i, agent in enumerate(self.agents):
            action = agent.choose(ge.get_observation(s, i), self.stream)
            self.actions.append(action)
            s.fighters[i].input = ge.get_action_from_index(action)
        self.tick()
        self.states.update(f.state.name for f in s.fighters)
        return s

    def attach(self, game):
        def advance_match():
            game.game_state = self.advance()
            return True
        game.game_loop.step = advance_match

    def record(self):
        return dict(seed=self.seed, fighters=ROSTER, weights=list(map(str, self.paths)),
                    stage=self.loop.state.stage.name, ticks=len(self.actions)//2,
                    actions_sha256=digest(self.actions), states=self.states,
                    rematches_after=self.restarts, forced_start=self.floor)


def start(seed, paths=WEIGHTS, floor=False):
    seed_all(seed)
    return Driver(ge.GameLoop(fresh(floor), headless=True), seed, paths, floor)


def checkpoints(out):
    paths = sorted(Path('checkpoints').rglob('*.npz'))
    assert len(paths) == 49 and SOURCE == ROOT
    records = []
    for path in paths:
        print('Load', path, flush=True)
        run = start(SEEDS[0], (path, path))
        for _ in range(600):
            state = run.advance()
        row = run.record()
        assert state.frame and row['ticks'] == 600 and sum(row['states'].values()) == 1200
        row.update(path=str(path), sha256=digest(path.read_bytes()), frame=state.frame,
                   positions=[f.position.to_tuple() for f in state.fighters],
                   stocks=[f.stocks for f in state.fighters], distinct_actions=len(set(run.actions)))
        records.append(row)
        print('Played', row['ticks'], row['actions_sha256'], flush=True)
    save(out / 'checkpoints.json', dict(sources=sources(), checkpoints=records))
    print('F5 checkpoints', len(records), 'of 49 played 600 ticks each, total', sum(r['ticks'] for r in records))


if __name__ == '__main__':
    checkpoints(folder(sys.argv[1]))
