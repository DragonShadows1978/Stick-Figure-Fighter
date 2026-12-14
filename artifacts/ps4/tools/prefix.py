"""PS4 differential replay and L41 readings."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from common import BASE, ROOT, SEEDS, TICKS, canonical, digest, folder, load, save
from readings import MISSES, PLATFORMS, RULES, f3, read_rows, support


# Prior art — McKeeman (1998) differential testing, SFF PS3 (2026) canonical SHA-256
# rows and PS4 F4 (2026) cutoff. PS4 checks every row and both measured boundaries.
# Unverified — lead to check "McKeeman Differential Testing for Software".
def compare(seed, original, candidate):
    cutoffs = dict.fromkeys(RULES)
    first = None
    divergence = None
    same = 0
    sequence = [sha256(), sha256()]
    prefix = sha256()
    for a, b in zip(original, candidate, strict=True):
        tick = a['tick']
        for i, fighter in enumerate(a['fighters']):
            for rule, reading in zip(RULES, support(fighter), strict=True):
                if reading in MISSES and cutoffs[rule] is None:
                    cutoffs[rule] = dict(tick=tick, index=tick - 1, player=i, reason=reading,
                                         position=fighter['position'], state=fighter['state'])
        ha, hb = (sha256(canonical(r)).digest() for r in (a, b))
        sequence[0].update(ha)
        sequence[1].update(hb)
        if ha == hb:
            same += 1
            if first is None:
                prefix.update(ha)
        elif first is None:
            first = tick
            divergence = dict(tick=tick, before=ha.hex(), after=hb.hex(),
                              changes=[dict(player=i, fields=sorted(k for k in x.keys() | y.keys()
                                                                   if canonical(x.get(k)) != canonical(y.get(k))))
                                       for i, (x, y) in enumerate(zip(a['fighters'], b['fighters'], strict=True))],
                              top_level=sorted(k for k in a.keys() | b.keys() if canonical(a.get(k)) != canonical(b.get(k))))
    assert len(original) == len(candidate) == TICKS
    n = TICKS if first is None else first - 1
    result = dict(seed=seed, first_difference=first, divergence=divergence, equal_rows=same, rows=TICKS,
                  equal_prefix=n, equal_prefix_sha256=prefix.hexdigest(),
                  reference_sha256=sequence[0].hexdigest(), final_sha256=sequence[1].hexdigest())
    for rule in RULES:
        hit = cutoffs[rule]
        t_star = hit['tick'] if hit else None
        required = TICKS if hit is None else t_star - 1
        result[rule] = dict(t_star=t_star, first_unsupported=hit, identical_before=n >= required,
                            required_equal=required, passed=n >= required and first == t_star)
    return result


def run_rows(out, seed):
    run = load(out / 'runs.json')['runs'][seed - SEEDS[0]]
    assert run['seed'] == seed
    return read_rows(out / 'traces' / f'{seed}.jsonl', run['file_sha256'])


def prefix(out, ref):
    ctrl = BASE / 'control'
    assert load(ref / 'runs.json') == load(ctrl / 'runs.json')
    assert (ref / 'starts.jsonl').read_bytes() == (out / 'starts.jsonl').read_bytes()
    assert all(r['forced_start'] for r in load(ref / 'runs.json')['runs'])
    assert all(f['position']['y'] == 510 and f['grounded'] for row in (out / 'starts.jsonl').read_bytes().splitlines()
               for f in json.loads(row)['fighters'])
    records = []
    for seed, left, right in zip(SEEDS, load(ref / 'runs.json')['runs'], load(out / 'runs.json')['runs'], strict=True):
        a, b = run_rows(ref, seed), run_rows(out, seed)
        r = compare(seed, a, b)
        assert r['reference_sha256'] == left['trace_sha256'] and r['final_sha256'] == right['trace_sha256']
        records.append(r)
        print(seed, 'first diff', r['first_difference'], 'equal prefix', r['equal_prefix'],
              *(f"{rule} t* {r[rule]['t_star']} {'PASS' if r[rule]['passed'] else 'RED'}" for rule in RULES))
    totals = {rule: sum(r[rule]['passed'] for r in records) for rule in RULES}
    save(out / 'f4_prefix.json', dict(reference=str(ref.relative_to(ROOT)), candidate=str(out.relative_to(ROOT)),
                                     equal_starts=42, passed=totals, total=len(records), seeds=records))
    for rule, n in totals.items():
        print('F4', rule, 'PASS' if n == 21 else 'RED', n, 'of 21')
    if min(totals.values()) != 21:
        sys.exit(1)


# Prior art — DeMillo, Lipton & Sayward (1978) mutation testing and SFF PS4 L41 (2026).
# PS4 perturbs only replay records. One width-unambiguous trace isolates the x defect.
# Unverified — lead to check "Hints on Test Data Selection mutation testing".
def ambiguous(rows):
    for r in rows:
        f = r['fighters'][1]
        if f['grounded']:
            x, y = f['position']['x'], f['position']['y']
            for _, px, py, w in PLATFORMS:
                if abs(y - (py - 40)) < 1 and (22.5 < px - x <= 25 or 22.5 < x - (px + w) <= 25):
                    return True
    return False


def write_mutant(src, dst, rows):
    old = src.read_bytes()
    new = b''.join(canonical(row) + b'\n' for row in rows)
    with dst.open('xb') as stream:
        stream.write(new)
    changes = [t for t, (a, b) in enumerate(zip(old.splitlines(), new.splitlines(), strict=True), 1) if a != b]
    assert changes == [1]
    return dict(source=str(src.relative_to(ROOT)), source_sha256=digest(old), replay_sha256=digest(new),
                changed_ticks=changes)


def replay(out, ref):
    dst = out / 'mutants'
    dst.mkdir()
    for seed in SEEDS:
        rows = run_rows(out, seed)
        if not ambiguous(rows):
            break
    else:
        seed = SEEDS[0]
        rows = run_rows(out, seed)
    f = rows[0]['fighters'][0]
    assert f['grounded'] and 240 <= f['position']['x'] <= 1040 and f['position']['y'] == 510
    old_x = f['position']['x']
    f['position']['x'] = 1040 + 30
    path = dst / 'f3.jsonl'
    log = write_mutant(out / 'traces' / f'{seed}.jsonl', path, rows)
    counts = f3(read_rows(path))
    save(dst / 'f3.json', dict(log, seed=seed, old_x=old_x, new_x=1070, results=counts))
    for rule in RULES:
        print('L41 F3', rule, 'seed', seed, 'misses', counts[rule]['misses'], 'of', counts['fighter_ticks'],
              'first', counts[rule]['first'])
    seed = SEEDS[0]
    rows = run_rows(out, seed)
    before = rows[0]['frame']
    rows[0]['frame'] += 1
    path = dst / 'f4.jsonl'
    log = write_mutant(out / 'traces' / f'{seed}.jsonl', path, rows)
    r = compare(seed, run_rows(ref, seed), read_rows(path))
    save(dst / 'f4.json', dict(log, seed=seed, old_frame=before, new_frame=before + 1, results=r))
    for rule in RULES:
        print('L41 F4', rule, 'seed', seed, 'pass', int(r[rule]['passed']), 'of 1',
              'first diff', r['first_difference'], 't*', r[rule]['t_star'])
    assert all(r[rule]['t_star'] > 1 and not r[rule]['passed'] for rule in RULES) and r['first_difference'] == 1
    assert all(counts[rule]['misses'] == counts[rule]['first'] == 1 for rule in RULES)


if __name__ == '__main__':
    {'replay': replay, 'prefix': prefix}[sys.argv[1]](folder(sys.argv[2]), Path(sys.argv[3]).resolve())
