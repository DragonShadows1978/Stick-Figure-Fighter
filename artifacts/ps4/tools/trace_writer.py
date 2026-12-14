"""PS4 state rows."""
from enum import Enum
from hashlib import sha256
import sys

import numpy as np

from common import PIN, SEEDS, TICKS, canonical, digest, folder, save
from match import SOURCE, sources, start


# Prior art — SFF PS3 trace_writer (2026) state schema, NIST FIPS 180-4 (2015) SHA-256.
# PS4 adds separate tick-zero evidence, seeded traces and import provenance.
# Unverified — lead to check "FIPS 180-4 SHA-256".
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


def trace(out, floor):
    assert SOURCE != PIN or floor
    traces = out / 'traces'
    traces.mkdir()
    runs = []
    with (out / 'starts.jsonl').open('xb') as initial:
        for seed in SEEDS:
            run = start(seed, floor=floor)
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
    save(out / 'runs.json', dict(sources=sources(), runs=runs, starts_sha256=digest((out / 'starts.jsonl').read_bytes())))


if __name__ == '__main__':
    trace(folder(sys.argv[1]), {'default': False, 'floor': True}[sys.argv[2]])
