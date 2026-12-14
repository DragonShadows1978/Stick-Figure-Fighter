"""PS3 trace writer."""
from enum import Enum
import json
import sys

import numpy as np

from stagekit import BASE, TICKS, digest, load, save, setup
from match import Driver, PS1_MATCH, fresh
from game_engine import GameLoop


# Prior art — SFF PS1 (2026) trace fields, NIST FIPS 180-4 (2015) SHA-256.
# PS3 reproduces the serialization and binds the comparison to its own BASE run.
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
    print('M6', receipt)
    save(out / 'trace.json', dict(receipt, per_tick_sha256=seq))
    assert receipt['actions_sha256'] == PS1_MATCH['actions_sha256']
    assert receipt['ps1_equal']
    assert seq == PS1_MATCH['per_tick_sha256']
    return receipt.get('passed', True)



if __name__ == '__main__':
    if not trace(setup(sys.argv[1])):
        sys.exit(1)
