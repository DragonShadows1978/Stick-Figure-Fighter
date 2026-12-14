"""PS4 A1 direct lead readings and prefix verification."""
import json
import re
import subprocess
import sys

from common import BASE, PS4, ROOT, SEEDS, TICKS, canonical, digest, folder, load, save
from prefix import compare, run_rows
from readings import MISSES, read_rows, support

LEAD = PS4 / 'lead/f3_probe_v2.py'
FINAL = PS4 / 'final'
REF = PS4 / 'reference'
CONTROL = BASE / 'control'
KEYS = ('edge', 'episodes', 'height')


# Prior art — SFF PS4 lead f3_probe_v2.py and audit.py (2026).
# A1 retains unedited stdout and counts both fighters for each input.
def probe(path, dest, ticks=TICKS, data=None):
    name = str(path.relative_to(ROOT)) if data is None else '/dev/stdin'
    raw = subprocess.check_output(['python3', str(LEAD.relative_to(ROOT)), name], input=data, timeout=30)
    with dest.open('xb') as file:
        file.write(raw)
    p1, p2, count = raw.decode().splitlines()
    assert count == f'ticks {ticks}'
    pair = []
    for i, line in enumerate((p1, p2)):
        assert line.startswith(f'fighter {i}: grounded past an edge ')
        idx, edge, episodes, height, *span = map(int, re.findall(r'\d+', line))
        assert idx == i and len(span) == (2 if height else 0)
        pair.append(dict(edge=edge, episodes=episodes, height=height, height_span=span))
    return dict(ticks=ticks, fighters=pair, misses=sum(f['edge'] + f['height'] for f in pair),
                stdout=str(dest.relative_to(ROOT)), sha256=digest(data if data is not None else path.read_bytes()))


def readings(out, arm):
    dst = out / 'probe_v2' / arm.name
    dst.mkdir(parents=True)
    results = []
    runs = load(arm / 'runs.json')['runs']
    with (out / f'{arm.name}_probe_v2.log').open('x') as log:
        for seed, run in zip(SEEDS, runs, strict=True):
            assert run['seed'] == seed and run['ticks'] == TICKS
            target = dst / f'{seed}.txt'
            r = probe(arm / 'traces' / f'{seed}.jsonl', target)
            assert r['sha256'] == run['file_sha256']
            log.write(f'{seed}\n' + target.read_text())
            results.append(dict(seed=seed, **r))
    totals = [{k: sum(r['fighters'][i][k] for r in results) for k in KEYS} for i in (0, 1)]
    misses = sum(r['misses'] for r in results)
    ticks = 2 * sum(r['ticks'] for r in results)
    assert ticks == 151200
    print(arm.name, 'probe v2', len(results), 'traces', totals, 'unsupported', misses, 'of', ticks)
    return dict(fighter_ticks=ticks, fighters=totals, misses=misses, seeds=results)


def baseline(out):
    hand = probe(PS4 / 'lead/l174_f3_hand_v2.jsonl', out / 'hand_v2.txt', 5)
    assert (out / 'hand_v2.txt').read_bytes() == (PS4 / 'lead/l174_f3_hand_v2.txt').read_bytes()
    print('L174', hand['fighters'])
    r = readings(out, BASE)
    save(out / 'baseline_v2.json', r)
    assert (out / 'probe_v2/baseline/20261213.txt').read_bytes() == (PS4 / 'lead/f3_probe_v2.txt').read_bytes()
    assert r['misses'] > 0
    print('F3 BASE RED', r['misses'], 'of', r['fighter_ticks'])


# Prior art — SFF PS4 A1 (2026) per-hurtbox rule and McKeeman (1998) differential testing.
# A1 checks the proposed reference tick on adjacent raw prefixes with the lead program.
# Unverified — lead to check "McKeeman Differential Testing for Software".
def cutoff(seed, rows, dst):
    path = REF / 'traces' / f'{seed}.jsonl'
    t = next((r['tick'] for r in rows if any(support(f)[1] in MISSES for f in r['fighters'])), None)
    lines = path.read_bytes().splitlines(keepends=True)
    before = TICKS if t is None else t - 1
    clean = probe(path, dst / f'{seed}_before.txt', before, b''.join(lines[:before]))
    assert clean['misses'] == 0
    hit = None
    if t is not None:
        hit = probe(path, dst / f'{seed}_at.txt', t, b''.join(lines[:t]))
        assert hit['misses'] > 0
    return dict(t_star=hit['ticks'] if hit else None, before=clean, at=hit)


def paired(seed, ref, candidate, dst):
    proof = cutoff(seed, ref, dst)
    result = compare(seed, ref, candidate)
    t = proof['t_star']
    assert result['hurtbox']['t_star'] == t
    passed = result['equal_prefix'] == proof['before']['ticks'] and result['first_difference'] == t
    assert passed == result['hurtbox']['passed']
    return dict(seed=seed, t_star=t, passed=passed, v2=proof, first_unsupported=result['hurtbox']['first_unsupported'],
                **{k: v for k, v in result.items() if k not in ('seed', 'probe', 'hurtbox')})


# Prior art — DeMillo, Lipton & Sayward (1978) mutation testing, SFF PS4 L41 (2026).
# A1 reuses the two one-field replays, measuring both with the amended rule.
# Unverified — lead to check "Hints on Test Data Selection mutation testing".
def replay(out):
    dst = out / 'mutants'
    dst.mkdir()
    seed = SEEDS[0]
    original = FINAL / 'traces' / f'{seed}.jsonl'
    first, rest = original.read_bytes().split(b'\n', 1)
    for name in ('f3', 'f4'):
        path = FINAL / 'mutants' / f'{name}.jsonl'
        record = load(path.with_suffix('.json'))
        assert record['source_sha256'] == digest(original.read_bytes()) and record['seed'] == seed
        one = json.loads(first)
        if name == 'f3':
            f = one['fighters'][0]
            assert f['grounded'] and f['position'] == {'x': 484, 'y': 510}
            f['position']['x'] = 1040 + 30
        else:
            one['frame'] += 1
        assert path.read_bytes() == canonical(one) + b'\n' + rest
        assert digest(path.read_bytes()) == record['replay_sha256']
        print(name, 'only tick 1 changed, remaining 3599 rows byte-identical', record['replay_sha256'])
    f3 = probe(FINAL / 'mutants/f3.jsonl', dst / 'f3_probe_v2.txt')
    print((dst / 'f3_probe_v2.txt').read_text(), end='')
    count = f3['misses']
    print('L41 F3 probe v2 seed', seed, 'misses', count, 'of', 2*TICKS)
    save(dst / 'f3.json', f3)
    assert count == f3['fighters'][0]['edge'] == 1
    r = paired(seed, run_rows(REF, seed), read_rows(FINAL / 'mutants/f4.jsonl'), dst)
    save(dst / 'f4.json', r)
    print('L41 F4 probe v2 seed', seed, 'pass', int(r['passed']), 'of 1 first diff', r['first_difference'],
          't*', r['t_star'])
    assert not r['passed'] and r['first_difference'] == 1 < r['t_star']


def final(out):
    base = load(out / 'baseline_v2.json')
    end = readings(out, FINAL)
    save(out / 'f3_support.json', dict(baseline=base, final=end))
    print('F3', 'PASS' if not end['misses'] else 'RED', end['misses'], 'of', end['fighter_ticks'])
    assert end['misses'] == 0


def prefix(out):
    left, right = (load(path / 'runs.json') for path in (REF, FINAL))
    assert left == load(CONTROL / 'runs.json')
    starts = (REF / 'starts.jsonl').read_bytes()
    assert starts == (CONTROL / 'starts.jsonl').read_bytes() == (FINAL / 'starts.jsonl').read_bytes()
    assert digest(starts) == left['starts_sha256'] == right['starts_sha256']
    players = [f for line in starts.splitlines() for f in json.loads(line)['fighters']]
    assert len(players) == 42 and all(f['position']['y'] == 510 and f['grounded'] for f in players)
    counts = readings(out, REF)
    save(out / 'reference_v2.json', counts)
    dst = out / 'probe_v2/cutoffs'
    dst.mkdir()
    records = []
    for seed, a, b, full in zip(SEEDS, left['runs'], right['runs'], counts['seeds'], strict=True):
        assert a['forced_start'] and not b['forced_start']
        assert (REF / 'traces' / f'{seed}.jsonl').read_bytes() == (CONTROL / 'traces' / f'{seed}.jsonl').read_bytes()
        r = paired(seed, run_rows(REF, seed), run_rows(FINAL, seed), dst)
        assert r['reference_sha256'] == a['trace_sha256'] and r['final_sha256'] == b['trace_sha256']
        assert bool(full['misses']) == (r['t_star'] is not None)
        records.append(r)
        print(seed, 't*', r['t_star'], 'first diff', r['first_difference'], 'equal prefix', r['equal_prefix'],
              'PASS' if r['passed'] else 'RED')
    total = sum(r['passed'] for r in records)
    same = sum(r['equal_prefix'] for r in records)
    save(out / 'f4_prefix.json', dict(reference=str(REF.relative_to(ROOT)), candidate=str(FINAL.relative_to(ROOT)),
                                     probe=str(LEAD.relative_to(ROOT)), equal_starts=len(players), passed=total,
                                     total=len(records), equal_prefix_rows=same, seeds=records))
    print('F4', 'PASS' if total == 21 else 'RED', total, 'of 21, equal prefix rows', same)
    assert total == 21


if __name__ == '__main__':
    assert digest(LEAD.read_bytes()) == '7b1ea57a71f0b97fb7fb524316286bae1f6816e2b92e71a613675bee89734477'
    {'baseline': baseline, 'replay': replay, 'final': final, 'prefix': prefix}[sys.argv[1]](folder(sys.argv[2]))
