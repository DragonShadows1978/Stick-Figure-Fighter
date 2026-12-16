"""PS5 seeded game driver."""
from collections import Counter
import os
from pathlib import Path
import random
import sys

import numpy as np

from common import PIN, ROOT, ROSTER, SEEDS, digest, folder, hashes, save, weights

SOURCE = PIN if os.environ.get('PS5_PIN') == '1' else ROOT
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SOURCE))
import game_engine as ge
import characters

for module in (ge, characters):
    assert Path(module.__file__).resolve().parent == SOURCE


def sources():
    return hashes([Path(m.__file__) for m in (ge, characters)])


# Prior art — SFF PS3/4 Actor (2026) sampler, PyTorch (Paszke et al. 2019), NumPy (Harris et al. 2020).
# PS5 reads the eight tensors by name on CPU. Unverified — lead to check "torch.load weights_only map_location".
class Actor:
    def __init__(self, path):
        import torch
        model = torch.load(path, weights_only=True, map_location='cpu')
        assert len(model) == 8

        def layer(name, outputs, inputs):
            w, b = (model[name + '.' + key].numpy() for key in ('weight', 'bias'))
            assert w.shape == (outputs, inputs) and b.shape == (outputs,)
            assert w.dtype == b.dtype == np.float32 and np.isfinite(w).all() and np.isfinite(b).all()
            return w, b

        self.trunk = (layer('fc1', 256, 21), layer('fc2', 256, 256))
        self.logits = layer('policy_head', 10, 256)
        self.value = layer('value_head', 1, 256)

    def choose(self, features, random):
        for w, b in self.trunk:
            features = np.maximum(w @ features + b, 0)
        assert np.isfinite(self.value[0] @ features + self.value[1]).all()
        scores = self.logits[0] @ features + self.logits[1]
        prob = np.exp(scores - scores.max())
        prob = (prob / prob.sum()).clip(1e-8, 1)
        return int(random.choice(10, p=prob / prob.sum()))


# Prior art — SFF PS3/4 Driver (2026). PS5 keeps the stream and allows mixed policy sets.
def fresh():
    state = ge.create_game('battlefield', *ROSTER)
    assert state.stage.name == 'Battlefield' and tuple(f.stats.name for f in state.fighters) == ROSTER
    assert all(f.grounded and f.position.y == 510 for f in state.fighters)
    return state


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)


class Driver:
    def __init__(self, seed, paths=None):
        seed_all(seed)
        self.loop = ge.GameLoop(fresh(), headless=True)
        self.paths = weights() if paths is None else paths
        self.seed = seed
        self.agents = [Actor(path) for path in self.paths]
        self.stream = np.random.RandomState(seed)
        self.actions = bytearray()
        self.states = Counter()
        self.restarts = []

    def advance(self):
        if self.loop.state.match_over:
            self.restarts.append(len(self.actions) // 2)
            self.loop.state = fresh()
        s = self.loop.state
        assert not s.paused and not s.match_over and len(s.fighters) == len(self.agents) == 2
        for i, agent in enumerate(self.agents):
            action = agent.choose(ge.get_observation(s, i), self.stream)
            self.actions.append(action)
            s.fighters[i].input = ge.get_action_from_index(action)
        self.loop.step()
        self.states.update(f.state.name for f in s.fighters)
        return s

    def record(self):
        return dict(seed=self.seed, fighters=ROSTER, weights=list(map(str, self.paths)),
                    stage=self.loop.state.stage.name, ticks=len(self.actions)//2,
                    actions_sha256=digest(self.actions), states=self.states,
                    rematches_after=self.restarts, forced_start=False)


def checkpoints(out):
    paths = sorted(Path('checkpoints').rglob('*.npz'))
    records = []
    for path in paths:
        run = Driver(SEEDS[0], (path, path))
        for _ in range(600):
            state = run.advance()
        record = run.record()
        assert state.frame and record['ticks'] == 600 and sum(record['states'].values()) == 1200
        records.append(dict(record, path=str(path), sha256=digest(path.read_bytes()),
                            stocks=[f.stocks for f in state.fighters], distinct_actions=len(set(run.actions))))
        print('Played', path, record['ticks'], record['actions_sha256'], flush=True)
    save(out / 'checkpoints.json', dict(sources=sources(), checkpoints=records))
    print('Loaded', len(records), 'policies for', sum(r['ticks'] for r in records), 'ticks')


if __name__ == '__main__':
    checkpoints(folder(sys.argv[1]))
