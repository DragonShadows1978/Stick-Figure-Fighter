"""Read back PS1 timing, inputs, hashes and test receipts from the worktree root."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re
import statistics

import numpy as np


ROOT = Path('artifacts/ps1')
BASE = ROOT / 'baseline'
FINAL = ROOT / 'final'


def read(path):
    return json.loads(path.read_bytes())


# Prior art — NIST FIPS 180-4 (2015), PS1 registration (2026) canonical rows and digest concatenation.
# PS1 compares the actual bytes, tick numbers and both digest levels. Unverified — lead to check "FIPS 180-4".
def trace(folder):
    stamps = read(folder/'trace.json')
    lines = (folder/'trace.jsonl').read_bytes().splitlines()
    assert len(lines) == 3600
    digests = []
    for tick, line in enumerate(lines, 1):
        row = json.loads(line)
        assert row['tick'] == tick and len(row['fighters']) == 2
        digests.append(sha256(line).hexdigest())
    assert digests == stamps['per_tick_sha256']
    combined = sha256(bytes.fromhex(''.join(digests))).hexdigest()
    assert combined == stamps['trace_sha256']
    print(folder, 'verified ticks', len(lines), 'trace', combined)
    return stamps


# Prior art — Hyndman & Fan (1996) type 7, Python statistics (PSF 2023) inclusive quantiles.
# PS1 reconstructs nanoseconds independently at each flip. Unverified — lead to check "statistics quantiles inclusive".
def intervals(folder, trace_record):
    raw = read(folder/'presents.json')
    for field in ('seed', 'fighters', 'weights', 'stage', 'actions_sha256', 'rematches_after'):
        assert raw[field] == trace_record[field]
    assert raw['resolution'] == [1280, 720] and raw['target_fps'] == 60
    assert raw['sprites'] == (folder != BASE)
    ticks = raw['tick_numbers']
    times = raw['timestamps_ns']
    n = 2 if folder == BASE else 1
    assert ticks == [i for i in range(1, 3602) for _ in range(n)]
    assert len(times) == len(ticks) and all(b>a for a,b in zip(times,times[1:]))
    ends = times[n-1::n]
    tick_ms = [(b-a)/1e6 for a, b in zip(ends, ends[1:])]
    assert tick_ms == raw['tick_end_intervals_ms']
    print(folder, raw['transport'], 'timestamps', len(times), 'presents/tick', n,
          'tick-end elapsed_ns', ends[-1]-ends[0])
    diffs = [b-a for a,b in zip(times[n-1:], times[n:])]
    assert len(diffs) == n * 3600
    for i in range(n):
        path = folder/('pacing.json' if i == 0 else 'pacing_2.json')
        r = read(path)
        window = diffs[3600*i:3600*(i+1)]
        assert r['offset'] == 3600*i and r['frames'] == 3600
        assert r['intervals_ms'] == [t/1e6 for t in window]
        q = statistics.quantiles(window, n=100, method='inclusive')
        assert list(np.percentile(r['intervals_ms'], (50,99))) == [r['p50_ms'],r['p99_ms']]
        late = sum(t>33300000 for t in window)
        conditions = [15700000 <= q[49] <= 17700000, q[98] <= 20000000, late <= 36]
        assert conditions == [r['pass_p50'],r['pass_p99'],r['pass_share']]
        assert all(conditions) == r['passed'] == (folder != BASE)
        assert late == r['over_33_3_ms'] and r['share_over_33_3_ms'] == late/3600
        print(path, 'frames', len(window), 'p50/p99 ns', q[49], q[98],
              'over 20 ms', sum(t>20000000 for t in window), 'over 33.3 ms', late,
              'elapsed_ns', sum(window), 'flags', conditions)
    return raw


def replay_readback():
    folder = ROOT/'iteration_03'
    replay = read(folder/'replay37.json')
    live = read(Path(replay['source']))['intervals_ms']
    replayed = replay['intervals_ms']
    changed = [i for i, t in enumerate(live) if t != replayed[i]]
    assert len(replayed) == len(live) == 3600
    assert changed == replay['altered_zero_based'] and len(changed) == 37
    assert all(live[i] <= 33.3 < replayed[i] for i in changed)
    assert sum(t > 33.3 for t in replayed) == 37
    log = (folder/'replay37.log').read_text()
    assert all(item in log for item in ('frame-count 3600', 'over-33.3 ms 37 / 3600', 'S1 RED', 'check exit=1'))
    print('same replay readback, altered intervals', len(changed), 'saved checker RED, exit 1')


def inputs():
    before = read(BASE/'input.json')
    after = read(FINAL/'input.json')
    assert before['total'] == after['total'] == len(before['cases']) == len(after['cases']) == 8
    for b, a in zip(before['cases'], after['cases']):
        assert (b['pid'],b['key'],b['press_after_frame']) == (a['pid'],a['key'],a['press_after_frame'])
        assert b['polls'] == 0 and b['action_tick'] is None and len(b['observed']) == 3
        assert a['polls'] == 3 and a['action_tick'] == 1
        sample = a['observed'][0]
        assert sample['frame'] == a['press_after_frame']+1 and sample['input']
        print(a['pid']+1, a['key'], 'action_tick', b['action_tick'], '->', a['action_tick'],
              sample['state'], 'dx/dy', sample['dx'], sample['dy'])


def files():
    changed = set()
    lines = (BASE/'sources.sha256').read_text().splitlines()
    for row in lines:
        expected, name = row.split('  ', 1)
        if sha256(Path(name).read_bytes()).hexdigest() != expected:
            changed.add(name)
    print('BASE source files', len(lines), 'changed', sorted(changed))
    assert changed == {'main.py', 'input_system.py', 'renderer.py', 'sprite_system.py'}
    for receipt in (ROOT/'lead/wt_inputs.sha256', BASE/'harness.sha256', FINAL/'delivery.sha256'):
        lines = receipt.read_text().splitlines()
        for row in lines:
            expected, name = row.split('  ', 1)
            assert sha256(Path(name).read_bytes()).hexdigest() == expected
        print(receipt, 'unchanged', len(lines))
    for name in ('trace.json','trace.jsonl','checkpoints.json'):
        assert (BASE/name).read_bytes() == (FINAL/name).read_bytes()
        print(name, 'byte-identical')
    cp = read(FINAL/'checkpoints.json')
    assert {Path(r['path']) for r in cp} == set(Path('checkpoints').rglob('*.npz'))
    for r in cp:
        assert sha256(Path(r['path']).read_bytes()).hexdigest() == r['sha256'] and r['ticks'] == 120
    print('checkpoints',len(cp),'ticks',sum(r['ticks'] for r in cp))


def tests():
    before = (BASE/'tests_02.log').read_text()
    after = (FINAL/'tests.log').read_text()
    failed = [set(re.findall(r'^FAILED (\S+)', s, re.M)) for s in (before,after)]
    assert len(failed[0]) == 9 and failed[0] == failed[1]
    assert all(len(re.findall(r'^E +RuntimeError: Cannot open display: :99$', s, re.M)) == 9 for s in (before,after))
    assert '9 failed, 56 passed' in before and '9 failed, 71 passed' in after
    retained = (FINAL/'retained_tests.log').read_text()
    names = re.findall(r'^(\S+::\S+) PASSED', retained, re.M)
    assert len(names) == len(set(names)) == 71
    assert sum(t.startswith('tests/test_ps1.py::') for t in names) == 15
    print('pytest passes by module', Counter(t.split('::')[0] for t in names))
    print('same nine display errors',sorted(failed[1]))


if __name__ == '__main__':
    files()
    replay_readback()
    b, a = [intervals(d,trace(d)) for d in (BASE,FINAL)]
    for field in ('stage','weights','fighters','seed','target_fps','resolution','transport','actions_sha256'):
        assert b[field] == a[field]
    inputs()
    tests()
    print('Data readback complete')
