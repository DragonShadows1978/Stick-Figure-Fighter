"""PS5 comparison-bar verification with the pre-optimization floor."""
from collections import Counter
from enum import Enum
from hashlib import sha256
import json
from pathlib import Path
import random
import sys
import zipfile

import numpy as np

from common import BASE, FINAL, PS5, ROOT, ROSTER, SEEDS, TICKS, canonical, digest, hashes, load, save, weights

CONTROL = PS5 / 'iteration2'
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(CONTROL))
import game_engine as ge
import characters

assert Path(ge.__file__).resolve() == CONTROL / 'game_engine.py'
assert Path(characters.__file__).resolve() == ROOT / 'characters.py'


# Prior art — SFF PS4 Actor and trace_writer (2026) original archive loader and row schema.
# PS5 replays with the old collision code. McKeeman (1998) differential testing.
# Unverified — lead to check "McKeeman Differential Testing for Software".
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


def encode(obj):
    if isinstance(obj, Enum):
        return type(obj).__name__ + '.' + obj.name
    if isinstance(obj, np.generic):
        return obj.item()
    return {k: v for k, v in vars(obj).items() if k != '_attack_data'}


def row(s, tick):
    record = {'tick': tick, 'frame': s.frame, 'fighters': s.fighters, 'projectiles': s.projectiles,
              'freeze': s.hit_freeze_frames, 'winner': s.winner, 'over': s.match_over,
              'combos': s.combo_counts, 'time_remaining': s.time_remaining}
    return canonical(record, encode)


# Prior art — SFF PS4 audit (2026) explicit F5 windows. PS5 also checks all stock values and restarts.
def count(out, replay):
    meta = load(out / 'runs.json')
    assert meta['policies'] == hashes(weights(True))
    logs = load(out / 'walkoffs.json')
    initials = (out / 'starts.jsonl').read_bytes()
    assert digest(initials) == meta['starts_sha256']
    hist = Counter()
    events, records = [], []
    checks = 0
    for seed, info, f5, opening in zip(SEEDS, meta['runs'], logs['seeds'], initials.splitlines(), strict=True):
        assert info['seed'] == f5['seed'] == seed and info['ticks'] == TICKS
        assert info['weights'] == list(map(str, weights(True)))
        raw = (out / 'traces' / f'{seed}.jsonl').read_bytes()
        assert info['file_sha256'] == digest(raw)
        start = json.loads(opening)
        previous = start
        damage = [set(), set()]
        hits = [0, 0]
        rematches = []
        counters = Counter()
        found = []
        if replay:
            np.random.seed(seed)
            random.seed(seed)
            stream = np.random.RandomState(seed)
            agents = [Actor(p) for p in weights(True)]
            loop = ge.GameLoop(ge.create_game('battlefield', *ROSTER), headless=True)
            assert opening == row(loop.state, 0)
            actions = bytearray()
        for tick, line in enumerate(raw.splitlines(), 1):
            current = json.loads(line)
            assert current['tick'] == tick
            if previous['over']:
                previous = start
                damage = [set(), set()]
                rematches.append(tick - 1)
            if replay:
                if loop.state.match_over:
                    loop.state = ge.create_game('battlefield', *ROSTER)
                for i, actor in enumerate(agents):
                    action = actor.choose(ge.get_observation(loop.state, i), stream)
                    actions.append(action)
                    loop.state.fighters[i].input = ge.get_action_from_index(action)
                loop.step()
                assert row(loop.state, tick) == line, (seed, tick)
                checks += 1
            for i, (x, y) in enumerate(zip(previous['fighters'], current['fighters'], strict=True)):
                assert y['stats']['name'] == ROSTER[i] and y['player_id'] == i
                counters[y['stocks']] += 1
                if x['stocks'] > y['stocks']:
                    assert x['stocks'] == y['stocks'] + 1
                    found.append((tick, i, not damage[i].intersection(range(tick - 180, tick))))
                if y['damage_percent'] > x['damage_percent']:
                    damage[i].add(tick)
                    hits[i] += 1
            previous = current
        assert rematches == info['rematches_after']
        assert tick == TICKS and sum(counters.values()) == 2 * TICKS
        if replay:
            assert digest(actions) == info['actions_sha256']
        assert found == [(e['tick'], e['player'], e['walkoff']) for e in f5['events']]
        hist.update(counters)
        events.extend(found)
        records.append(dict(seed=seed, stocks_histogram=counters, damage_increases=hits, rematches=rematches,
                            losses=len(found), walkoffs=sum(e[2] for e in found), replayed_rows=TICKS if replay else 0,
                            final_stocks=[f['stocks'] for f in previous['fighters']]))
        print(out.name, seed, counters, 'damage increases', hits, 'losses', len(found), 'replayed', replay)
    assert logs['losses'] == len(events) and logs['walkoffs'] == sum(e[2] for e in events)
    return dict(stock_values=hist, observations=sum(hist.values()), rematches=sum(len(r['rematches']) for r in records),
                damage_increases=[sum(r['damage_increases'][i] for r in records) for i in (0, 1)],
                losses=len(events), walkoffs=sum(e[2] for e in events), replay_rows=checks, seeds=records)


if __name__ == '__main__':
    original = count(BASE, False)
    fixed = count(FINAL, True)
    print('untouched', {k: v for k, v in original.items() if k != 'seeds'})
    print('fixed', {k: v for k, v in fixed.items() if k != 'seeds'})
    assert fixed['observations'] == 151200 and fixed['replay_rows'] == 75600
    assert fixed['stock_values'] == {3: 151200} and not fixed['rematches']
    assert original['walkoffs'] == 70 and original['losses'] == 106
    assert fixed['walkoffs'] == fixed['losses'] == 0
    save(FINAL / 'stock_audit.json', dict(sources=hashes([Path(ge.__file__), ROOT / 'game_engine.py',
                                                          ROOT / 'characters.py', *weights(True)]),
                                           untouched=original, fixed=fixed))
