"""PS5 state rows."""
import argparse
from enum import Enum
from hashlib import sha256

import numpy as np

from common import SEEDS, TICKS, canonical, digest, folder, hashes, save, weights
from match import Driver, sources


# Prior art — SFF PS3/4 trace_writer (2026) rows, NIST FIPS 180-4 (2015) SHA-256.
# PS5 adds mixed assignments. Unverified — lead to check "FIPS 180-4 SHA-256".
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


def trace(out, paths=None):
    traces = out / 'traces'
    traces.mkdir()
    runs = []
    with (out / 'starts.jsonl').open('xb') as initial:
        for seed in SEEDS:
            run = Driver(seed, paths)
            initial.write(row(run.loop.state, 0) + b'\n')
            stream = sha256()
            seq = sha256()
            with (traces / f'{seed}.jsonl').open('xb') as file:
                for tick in range(1, TICKS + 1):
                    buf = row(run.advance(), tick)
                    seq.update(sha256(buf).digest())
                    stream.update(buf + b'\n')
                    file.write(buf + b'\n')
            info = dict(run.record(), file_sha256=stream.hexdigest(), trace_sha256=seq.hexdigest())
            assert info['ticks'] == TICKS and sum(info['states'].values()) == 2 * TICKS
            print(seed, TICKS, info['file_sha256'], 'rematches after', info['rematches_after'], flush=True)
            runs.append(info)
    save(out / 'runs.json', dict(sources=sources(), policies=hashes(run.paths), runs=runs,
                                 starts_sha256=digest((out / 'starts.jsonl').read_bytes())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--shipped', action='store_true')
    group.add_argument('--shipped-player', type=int, choices=(1, 2))
    args = parser.parse_args()
    paths = None
    if args.shipped:
        paths = weights(True)
    if args.shipped_player:
        paths = tuple(weights(i == args.shipped_player)[i-1] for i in (1, 2))
    trace(folder(args.out), paths)
