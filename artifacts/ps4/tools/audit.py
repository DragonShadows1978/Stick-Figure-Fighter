"""PS4 baseline and delivery receipt checks."""
from collections import Counter
from itertools import pairwise
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from common import BASE, PS4, ROOT, SEEDS, TICKS, digest, folder, load, save


# Prior art — SFF PS4 lead probe (2026). PS4 checks literal output for all seeds;
# the independent loss recount uses percent transitions in each explicit F5 window.
def recount(out):
    f3 = load(out / 'f3_support.json')
    f5 = load(out / 'f5_walkoffs.json')
    raw = []
    events = []
    initial = (out / 'starts.jsonl').read_bytes().splitlines()
    for seed, s, losses, start in zip(SEEDS, f3['seeds'], f5['seeds'], initial, strict=True):
        assert seed == s['seed'] == losses['seed']
        path = out / 'traces' / f'{seed}.jsonl'
        result = subprocess.check_output([sys.executable, PS4 / 'lead/f3_probe.py', path], timeout=30, text=True)
        lines = result.splitlines()
        assert len(lines) == 3 and lines[-1] == 'ticks 3600'
        for i, player in enumerate(s['probe']['fighters']):
            parsed = list(map(int, re.findall(r'\d+', lines[i])))[:4]
            assert parsed == [i, player['edge'], player['episodes'], player['height']]
        raw.append(str(seed) + '\n' + result)
        assert len((out / 'support' / f'{seed}.jsonl').read_bytes().splitlines()) == TICKS
        history = [json.loads(start), *(json.loads(line) for line in path.read_bytes().splitlines())]
        assert len(history) == TICKS + 1
        found = []
        for i in (0, 1):
            damage = set()
            for tick, (a, b) in enumerate(pairwise(history), 1):
                if a['over']:
                    a = history[0]
                    damage.clear()
                before, after = a['fighters'][i], b['fighters'][i]
                if before['stocks'] > after['stocks']:
                    hits = sorted(damage.intersection(range(tick - 180, tick)))
                    found.append((tick, i, not hits))
                    events.append(dict(seed=seed, tick=tick, player=i, damage_in_window=hits, walkoff=not hits))
                if after['damage_percent'] > before['damage_percent']:
                    damage.add(tick)
        assert sorted(found) == sorted((e['tick'], e['player'], e['walkoff']) for e in losses['events'])
        assert sum(flag for _, _, flag in found) == losses['walkoffs']
    with (out / 'lead_all.log').open('x') as target:
        target.write(''.join(raw))
    assert f5['losses'] == len(events) and f5['walkoffs'] == sum(e['walkoff'] for e in events)
    save(out / 'loss_check.json', events)
    print('Literal lead readings matched', len(raw), 'seeds. Loss windows matched', len(events), 'events,',
          f5['walkoffs'], 'qualifying.')


# Prior art — SFF PS3 audit (2026), pytest project (2024) JUnit XML.
# PS4 compares exact names and failure reasons to both BASE records.
# Unverified — lead to check "pytest junitxml".
def outcomes(out):
    cases = ET.parse(out / 'tests.xml').findall('.//testcase')
    result = {}
    for case in cases:
        name = case.get('classname').replace('.', '/') + '.py::' + case.get('name')
        assert name not in result
        assert all(c.tag == 'failure' for c in case)
        failure = case.find('failure')
        result[name] = failure.get('message') if failure is not None else 'pass'
    assert len(result) == len(cases)
    return result


def tests(out):
    old, new = outcomes(BASE), outcomes(out)
    lead_log = (PS4 / 'lead/base_tests.log').read_text()
    lead_red = set(re.findall(r'^FAILED (\S+) ', lead_log, re.M))
    assert '9 failed, 96 passed' in lead_log and len(lead_red) == 9
    assert {k for k, v in old.items() if v != 'pass'} == lead_red
    assert Counter(old.values()) == {'pass': 96, 'RuntimeError: Cannot open display: :99': 9}
    retained = [k for k, v in old.items() if v == 'pass' and new.get(k) == 'pass']
    extra = {k: v for k, v in new.items() if k not in old}
    save(out / 'test_names.json', dict(baseline=old, current=new, retained=retained, added=extra))
    print('Suite', Counter(new.values()), 'retained', len(retained), 'of 96, added', Counter(extra.values()))
    assert len(retained) == 96 and set(old) <= set(new)
    assert all(new[k] in ('pass', old[k]) for k in lead_red)
    if out != BASE:
        assert extra and all(k.startswith('tests/test_ps4.py::') and v == 'pass' for k, v in extra.items())


def checkpoints(out):
    files = sorted((ROOT / 'checkpoints').rglob('*.npz'))
    assert len(files) == 49
    records = load(out / 'checkpoints.json')['checkpoints']
    for path, rec, old in zip(files, records, load(BASE / 'checkpoints.json')['checkpoints'], strict=True):
        assert str(path.relative_to(ROOT)) == rec['path'] == old['path']
        assert digest(path.read_bytes()) == rec['sha256'] == old['sha256']
        assert rec['ticks'] == 600 and sum(rec['states'].values()) == 1200 and rec['frame'] > 0
        assert rec['weights'] == [rec['path']] * 2
    print('Checkpoint files and 600-tick records', len(records))


if __name__ == '__main__':
    arm = folder(sys.argv[1])
    tests(arm)
    checkpoints(arm)
    recount(arm)
