"""PS5 receipt integrity and stop record."""
import ast
from collections import Counter
import io
import re
import tokenize
import xml.etree.ElementTree as ET

from common import BASE, CHARACTERS, DEFAULT, FINAL, PIN, PS5, ROOT, ROSTER, SEEDS, canonical, digest, hashes, load, save, weights

ACCEPTED = FINAL / 'accepted'
STOP = 'PLAN_PS5_WALK.md lines 50-51 require strictly fewer than zero walk-offs on the fixed game.'


# Prior art — SFF PS4 audit.py (2026) named JUnit comparisons, pytest (2024).
# PS5 compares against both BASE and the two local iterations. Unverified — lead to check "pytest junitxml".
def outcomes(directory):
    cases = ET.parse(directory / 'tests.xml').findall('.//testcase')
    result = {}
    for case in cases:
        key = case.get('classname').replace('.', '/') + '.py::' + case.get('name')
        assert key not in result and all(c.tag == 'failure' for c in case)
        result[key] = case[0].get('message') if len(case) else 'pass'
    print(directory.relative_to(PS5), len(result), Counter(result.values()))
    return result


def tests():
    local = outcomes(BASE)
    one, two, three = [outcomes(PS5 / f'iteration{i}') for i in (1, 2, 3)]
    delivery = outcomes(ACCEPTED)
    failed = set(re.findall(r'^FAILED (\S+)', (PS5 / 'lead/base_tests.txt').read_text(), re.M))
    lead_pass = set(local) - failed
    seat_pass = {k for k, v in local.items() if v == 'pass'}
    extra = set(delivery) - set(local)
    assert len(local) == 137 and len(lead_pass) == 126 and len(seat_pass) == 128
    assert lead_pass <= seat_pass and all(delivery[k] == v for k, v in local.items())
    assert delivery == three and len(extra) == 76
    assert all(delivery[k] == 'pass' and k.startswith('tests/test_ps5_pt.py::') for k in extra)
    prior_failures = {k for k in delivery if delivery[k] != 'pass'}
    assert len(prior_failures) == 9 and all(local[k] == 'RuntimeError: Cannot open display: :99' for k in prior_failures)
    for prev in (one, two):
        assert prev.keys() == delivery.keys()
        assert [k for k in prev if prev[k] != delivery[k]] == ['test_characters.py::test_headless_match']
    save(FINAL / 'test_names.json', dict(lead_passed=len(lead_pass), lead_retained=len(lead_pass & seat_pass),
         seat_retained=len(seat_pass), new_passed=len(extra), lead_failed=sorted(failed), baseline=local,
         final=delivery, earlier_speed_errors=[r['test_characters.py::test_headless_match'] for r in (one, two)]))


# Prior art — SFF PS4 source_check (2026), PSF ast and tokenize (2023).
# PS5 checks the deltas by method. Unverified — lead to check "Python 3.12 ast tokenize".
def parse(path):
    src = path.read_text()
    tree = ast.parse(src)
    tokens = tokenize.generate_tokens(io.StringIO(src).readline)
    without = tokenize.untokenize([t for t in tokens if t.type != tokenize.COMMENT])
    assert ast.dump(tree) == ast.dump(ast.parse(without))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            assert '\n' not in (ast.get_docstring(node) or '')
    return tree


def sources():
    original, candidate = [parse(p / 'game_engine.py') for p in (PIN, ROOT)]
    parse(ROOT / 'tests/test_ps5_pt.py')
    for p in (PS5 / 'tools').glob('*.py'):
        parse(p)
    methods = []
    for tree in (original, candidate):
        loop = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'GameLoop')
        methods.append({n.name: ast.dump(n) for n in loop.body if isinstance(n, ast.FunctionDef)})
        loop.body = [n for n in loop.body if not isinstance(n, ast.FunctionDef)]
    candidate.body = [n for n in candidate.body if not isinstance(n, ast.Assign) or
                      not any(isinstance(t, ast.Name) and t.id == '_ATTACK_STATES' for t in n.targets)]
    assert ast.dump(original) == ast.dump(candidate)
    previous, current = methods
    changed = sorted(name for name in previous.keys() | current.keys() if previous.get(name) != current.get(name))
    assert changed == ['_ground_speed', '_handle_platform_collision', '_update_fighter', '_update_normal']
    assert (ROOT / 'game_engine.py').read_bytes() == (PS5 / 'iteration3/game_engine.py').read_bytes()
    assert set(p.as_posix() for p in ROOT.glob('*.py')) == {str(ROOT / line[66:]) for line in
           (BASE / 'sources.sha256').read_text().splitlines() if '/' not in line[66:]}
    for line in (BASE / 'sources.sha256').read_text().splitlines():
        if line[66:] != 'game_engine.py':
            assert digest((ROOT / line[66:]).read_bytes()) == line[:64]
    for line in (BASE / 'inputs.sha256').read_text().splitlines():
        assert digest((ROOT / line[66:]).read_bytes()) == line[:64]
    assert not DEFAULT.exists()
    print('Changed or added methods', changed, 'plus _ATTACK_STATES')
    print('Parse identity after removing comments verified, 60 other sources and all 122 inputs equal')
    return changed


# Prior art — SFF PS4 audit and PS5 P1 (2026) per-tick comparison, FIPS 180-4 (NIST 2015) hashing.
# PS5 binds all iterations to their own source. Unverified — lead to check "FIPS 180-4 SHA-256".
def moves():
    arms = [PS5 / f'iteration{i}' for i in (1, 2, 3)]
    data = [load(p / 'p1_moves.json') for p in arms]
    for path, measured in zip(arms, data, strict=True):
        assert digest((path / 'game_engine.py').read_bytes()) == measured['sources']['game_engine.py']
    assert (arms[0] / 'p1_moves.json').read_bytes() == (FINAL / 'p1_moves.json').read_bytes()
    assert (arms[2] / 'p1_moves.json').read_bytes() == (ACCEPTED / 'p1_moves.json').read_bytes()
    assert data[0]['cases'] == data[1]['cases'] == data[2]['cases']
    case_hash = digest(canonical(data[2]['cases']))
    assert data[2]['sources'] == load(FINAL / 'runs.json')['sources']
    old = load(BASE / 'p1_moves.json')
    hist = Counter()
    for initial, now in zip(old['cases'], data[2]['cases'], strict=True):
        assert all(initial[k] == now[k] for k in ('move', 'direction', 'character', 'duration', 'entry', 'walk'))
        hist[(now['character'], now['direction'])] += 1
        assert now['before_travel_px'] == initial['travel_px'] and now['passed']
        if now['set_speed']:
            assert initial['samples'] == now['samples']
        else:
            assert now['travel_px'] < initial['travel_px']
            for s in now['samples']:
                expected = s['previous_vx'] * 0.85
                assert abs(s['vx'] - (expected if abs(expected) >= .1 else 0)) <= 1e-9
                assert abs(s['dx'] - s['vx']) <= 1e-9
    assert len(hist) == 8 and set(hist.values()) == {13}
    print('P1', old['passed'], '->', data[2]['passed'], 'of', data[2]['total'], 'cases SHA256', case_hash)
    save(FINAL / 'p1_reproduction.json', dict(cases=104, samples=3834, identical_all_iterations=True,
         canonical_cases_sha256=case_hash, recorded='final/p1_moves.json', delivery='final/accepted/p1_moves.json',
         sources=[d['sources'] for d in data], receipts=hashes([p / 'p1_moves.json' for p in (*arms, FINAL, ACCEPTED)])))


def stop_receipts():
    pinned = load(BASE / 'runs.json')
    fixed = load(FINAL / 'runs.json')
    assert pinned == load(PS5 / 'reference/runs.json')
    assert pinned['policies'] == fixed['policies'] == hashes(weights(True))
    assert fixed['sources'] == hashes([ROOT / 'game_engine.py', ROOT / 'characters.py'])
    assert all(r['weights'] == list(map(str, weights(True))) for r in fixed['runs'])
    assert all((PS5 / 'reference/traces' / f'{s}.jsonl').read_bytes() ==
               (BASE / 'traces' / f'{s}.jsonl').read_bytes() for s in SEEDS)
    prefix = load(PS5 / 'p2_prefix.json')
    assert prefix == load(FINAL / 'p2_prefix.json') == load(PS5 / 'results/p2_prefix.json')
    for seed, item in zip(SEEDS, prefix['seeds'], strict=True):
        assert seed == item['seed'] and item['passed'] and item['first_difference'] >= item['t_star']
        assert item['divergence']['top_level'] == ['fighters']
        for p in item['divergence']['players']:
            assert p['fields'] in ([], ['position', 'velocity'])
    print('P2', prefix['passed'], 'seeds, starts', prefix['equal_starts'], 'required rows',
          sum(r['required_equal'] for r in prefix['seeds']), 'equal prefixes', sum(r['equal_prefix'] for r in prefix['seeds']))
    t1 = dict(status='NOT RUN', reason=STOP, command=None, games=0, planned_games=1600, seeds_used=[],
              training_wall_seconds=0, measured_seconds_per_game=None, policies_sha256={})
    save(PS5 / 't1_training/status.json', t1)
    results = load(BASE / 't2_vs_random.json')
    assert results['shipped'] and list(results['results']) == list(CHARACTERS[:-1])
    for rec in results['results'].values():
        assert [r['seed'] for r in rec['games']] == list(range(1, 101))
        assert all(r['policy_player'] == (r['seed']-1)%2 for r in rec['games'])
        assert rec['wins'] == sum(r['winner'] == r['policy_player'] for r in rec['games'])
    t2 = dict(status='NOT RUN ON FIXED GAME', reason=STOP, untouched_shipped=results,
              fixed_shipped=None, fixed_retrained=None, no_bar=['GRAB'])
    audit = load(FINAL / 'stock_audit.json')
    arms = {}
    travel = {}
    for directory, name, source in ((BASE, 'untouched_shipped', 'untouched'), (FINAL, 'fixed_shipped', 'fixed')):
        record = load(directory / 'walkoffs.json')
        stats = load(directory / 'scores.json')
        assert audit[source]['losses'] == record['losses'] and audit[source]['walkoffs'] == record['walkoffs']
        assert sum(stats['players'][n]['walkoffs'] for n in ROSTER) == record['walkoffs']
        arms[name] = dict(**record, players=stats['players'], completed=stats['completed'], unfinished=stats['unfinished'])
        d = load(directory / 'travel_by_state.json')
        travel[name] = {k: v for k, v in d.items() if k != 'seeds'}
    assert arms['fixed_shipped']['walkoffs'] == arms['fixed_shipped']['losses'] == 0
    assert audit['fixed']['stock_values'] == {'3':151200}
    t3 = dict(status='BLOCKED', reason=STOP, minimum_possible=0, required_less_than=0, fixed_retrained=None, **arms)
    t4 = dict(status='PARTIAL', reason=STOP, fixed_retrained=None, head_to_head=None, **travel)
    for filename, data in [('t2_vs_random.json', t2), ('t3_walkoffs.json', t3), ('t4_report.json', t4)]:
        for path in (PS5, FINAL):
            save(path / filename, data)
    save(FINAL / 'default.json', dict(default_paths=list(map(str, weights())), default_loaded=False,
         shipped_paths=list(map(str, weights(True))), shipped_flag='--shipped', shipped_match_count=len(fixed['runs']),
         reason=STOP))
    print('T3', arms['untouched_shipped']['walkoffs'], '->', arms['fixed_shipped']['walkoffs'],
          'fixed losses', arms['fixed_shipped']['losses'], 'minimum possible 0. Training withheld.')


if __name__ == '__main__':
    tests()
    sources()
    moves()
    stop_receipts()
