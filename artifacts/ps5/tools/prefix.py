"""PS5 carried velocity and unmasked differential replay."""
from hashlib import sha256
import sys

from common import BASE, PS5, SEEDS, TICKS, canonical, folder, load, save, weights
from readings import ATTACKS, rows


# Prior art — SFF PS3/4 (2026) canonical rows, McKeeman (1998) differential testing,
# NIST FIPS 180-4 (2015) SHA-256. PS5 adds the movement and previous-tick boundaries.
# Unverified — lead to check "McKeeman Differential Testing for Software", "FIPS 180-4 SHA-256".
def compare(seed, start, original, candidate):
    first = movement = carried = changes = None
    same = 0
    prefix = sha256()
    seq = [sha256(), sha256()]
    previous = start
    for a, b in zip(original, candidate, strict=True):
        tick = a['tick']
        if previous['over']:
            previous = start
        for f, old in zip(a['fighters'], previous['fighters'], strict=True):
            if not f['grounded'] or f['state'].split('.')[1] not in ATTACKS or not f['velocity']['x']:
                continue
            move = f['current_attack']['attack_type']
            if move == 'AttackType.SIDE_SPECIAL':
                continue
            point = dict(tick=tick, player=f['player_id'], move=move, frame=f['attack_frame'],
                         previous_state=old['state'], previous_vx=old['velocity']['x'], vx=f['velocity']['x'])
            if movement is None:
                movement = point
            if carried is None and old['velocity']['x'] != 0:
                carried = point
        previous = a
        ha, hb = (sha256(canonical(r)).digest() for r in (a, b))
        seq[0].update(ha)
        seq[1].update(hb)
        if ha == hb:
            same += 1
            if first is None:
                prefix.update(ha)
        elif first is None:
            first = tick
            changes = dict(tick=tick, before=ha.hex(), after=hb.hex(),
                           top_level=[k for k in a if canonical(a[k]) != canonical(b[k])],
                           players=[dict(player=i, fields=[k for k in x if canonical(x[k]) != canonical(y[k])],
                                         vx_before=x['velocity']['x'], vx_after=y['velocity']['x'])
                                    for i, (x, y) in enumerate(zip(a['fighters'], b['fighters'], strict=True))])
    assert len(original) == len(candidate) == TICKS
    n = TICKS if first is None else first - 1
    required = TICKS if carried is None else carried['tick'] - 1
    earliest = TICKS if movement is None else movement['tick'] - 1
    return dict(seed=seed, t_star=carried and carried['tick'], carry=carried, first_nonzero_attack=movement,
                required_equal=required, first_difference=first, divergence=changes, equal_rows=same, rows=TICKS,
                equal_prefix=n, equal_prefix_sha256=prefix.hexdigest(), reference_sha256=seq[0].hexdigest(),
                final_sha256=seq[1].hexdigest(), passed=n >= required and n >= earliest)


def prefix(out, ref, dest):
    old = load(ref / 'runs.json')
    new = load(out / 'runs.json')
    assert load(BASE / 'runs.json') == old
    assert old['policies'] == new['policies'] and list(old['policies']) == [str(p) for p in weights(True)]
    assert (BASE / 'starts.jsonl').read_bytes() == (ref / 'starts.jsonl').read_bytes() == (out / 'starts.jsonl').read_bytes()
    records = []
    for seed, (left, start, a), (right, new_start, b) in zip(SEEDS, rows(ref), rows(out), strict=True):
        assert left['seed'] == right['seed'] == seed and left['weights'] == right['weights']
        assert start == new_start
        r = compare(seed, start, a, b)
        assert r['reference_sha256'] == left['trace_sha256'] and r['final_sha256'] == right['trace_sha256']
        records.append(r)
        print(seed, 't*', r['t_star'], 'first diff', r['first_difference'], 'equal prefix', r['equal_prefix'],
              'PASS' if r['passed'] else 'RED')
    passed = sum(r['passed'] for r in records)
    save(dest / 'p2_prefix.json', dict(reference=str(ref.relative_to(PS5)), fixed=str(out.relative_to(PS5)),
                                      equal_starts=42, passed=passed, total=len(records), seeds=records))
    print('P2', 'PASS' if passed == 21 else 'RED', passed, 'of 21')
    if passed != 21:
        sys.exit(1)


if __name__ == '__main__':
    prefix(*(folder(arg) for arg in sys.argv[1:]))
