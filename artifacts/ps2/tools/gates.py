"""PS2 R1 reference parity, R2 primary draw replay and calibration."""
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from runtime import BASE, ROOT, TICKS, digest, load, save, setup
from capture import JOINTS, PAIRS, SpriteSystem, baked, xy

LIMIT = .01


def rows(out, name):
    with (out / (name + '.jsonl')).open() as file:
        return [json.loads(line) for line in file]


def key(row):
    return row['move'], row['u']


# Prior art — Full_Assets/rig.js and app.jsx (SFF 2026), Euclid (c. 300 BCE) distance in the plane.
# PS2 compares unrounded Euclidean distances over the complete requested census.
# Unverified — lead to check "Euclid Elements I.47".
def distances(a, b):
    assert a.shape == b.shape and a.shape[-2:] == (18, 2)
    assert np.isfinite(a).all() and np.isfinite(b).all()
    diff = a - b
    return np.hypot(diff[..., 0], diff[..., 1])


def sample(row, base_cache=None):
    move, u = key(row)
    if base_cache is not None:
        i, t = divmod(7*u, 1)
        a = base_cache.pose('rush', move, int(i))
        if t:
            a = a.tween(base_cache.pose('rush', move, int(i+1)), t)
        return xy(baked(a))
    from fighter_rig import pose_at
    p = pose_at(move, u, loop=row.get('loop'))
    return xy(p[name] for name in JOINTS)


def r1(out):
    frames = rows(out, 'draws') + rows(out, 'pair_draws')
    times = sorted(set(map(key, frames)))
    ref = Path(__file__).with_name('reference.js')
    result = subprocess.run(['timeout', '30s', 'node', str(ref)],
                            input=json.dumps(dict(phases=times, joints=JOINTS)), text=True,
                            stdout=subprocess.PIPE, check=True)
    js = json.loads(result.stdout)
    with (out / 'r1_node.json').open('x') as dst:
        dst.write(result.stdout + '\n')
    grid = js['grid']
    assert len(grid) == len(set(map(key, grid))) == 12*72
    assert list(map(key, js['extra'])) == times
    cache = SpriteSystem().cache if out == BASE else None
    distances_by_joint = distances(np.array([sample(row, cache) for row in grid]),
                                   np.array([row['points'] for row in grid]))
    groups = defaultdict(list)
    for row, d in zip(grid, distances_by_joint, strict=True):
        idx = int(d.argmax())
        groups[row['move']].append(dict(u=row['u'], loop=row['loop'], max_joint_error=float(d[idx]),
                                        joint=JOINTS[idx], within=bool(d[idx] <= LIMIT)))
    assert len(groups) == 12 and all(len(g) == 72 for g in groups.values())
    summary = {}
    for name, samples in groups.items():
        worst = max(s['max_joint_error'] for s in samples)
        summary[name] = dict(max_joint_error=worst, samples=samples)
        print('R1', name, len(samples), 'max', worst)
    peak = float(distances_by_joint.max())
    passed = int((distances_by_joint.max(axis=1) <= LIMIT).sum())
    method = 'PS1 baked pose diagnostic (no port)' if cache else 'Python rig'
    info = dict(method=method, node=js['node'], moves=len(groups), samples_per_move=72, joints=JOINTS,
                samples=len(grid), within=passed, max_joint_error=peak, tolerance=LIMIT, units='rig',
                additional_draw_phases=len(times), passed=peak <= LIMIT and cache is None)
    print('R1', 'PASS' if info['passed'] else 'RED', info)
    save(out / 'r1_parity.json', dict(info, by_move=summary,
         reference_sha256={f:digest((ROOT / 'Full_Assets' / f).read_bytes()) for f in ('animations.js','rig.js')}))
    return info['passed']


def targets(out):
    js = load(out / 'r1_node.json')['extra']
    result = {}
    worst = 0
    for row in js:
        raw = np.asarray(row['points'])
        points = raw if out == BASE else np.asarray(sample(dict(move=row['move'], u=row['u'])))
        worst = max(worst, float(distances(points, raw).max()))
        result[key(row)] = points
    return result, worst


def track(raw, goal):
    d = distances(raw, goal).max(axis=-1)
    moved = (goal[1:] != goal[:-1]).any(axis=(1, 2))
    held = (raw[1:] == raw[:-1]).all(axis=(1, 2))
    repeated = (np.flatnonzero(held & moved) + 2).tolist()
    bad = (np.flatnonzero(d > LIMIT) + 1).tolist()
    return dict(frames=len(raw), within=len(raw)-len(bad), outside=len(bad), max_joint_error=float(d.max()),
                moving=int(moved.sum()), repeated=len(repeated), repeat_ticks=repeated, outside_ticks=bad)


def score(raw, goal):
    assert raw.shape == goal.shape == (TICKS, 2, len(JOINTS), 2)
    players = [dict(player=i, **track(raw[:, i], goal[:, i])) for i in (0, 1)]
    within = sum(p['within'] for p in players)
    held = sum(p['repeated'] for p in players)
    return dict(fighter_frames=TICKS*2, within=within, outside=TICKS*2-within, repeated=held,
                max_joint_error=max(p['max_joint_error'] for p in players), fighters=players,
                pass_a=within == TICKS*2, pass_b=held == 0)


def inputs(out, expected):
    draws = rows(out, 'draws')
    assert [(r['tick'], r['player']) for r in draws] == [(i+1, j) for i in range(TICKS) for j in range(2)]
    assert {r['renderer'] for r in draws} == {load(out / 'match.json')['renderer']}
    if out != BASE:
        for a, b in zip(draws, rows(BASE, 'draws'), strict=True):
            for field in ('player','tick','state','state_frame','attack_frame','move','palette','u','facing_right'):
                assert a[field] == b[field], (a['tick'], field)
    layout = TICKS, 2, len(JOINTS), 2
    return (np.array([r['points'] for r in draws]).reshape(layout),
            np.array([expected[key(r)] for r in draws]).reshape(layout))


# Prior art — PS2 L41 (2026), mutation testing (DeMillo, Lipton & Sayward 1978).
# PS2 perturbs a copy of the saved draw arrays. Unverified — lead to check "Hints on test data selection".
def mutants(out):
    assert out != BASE
    goal, _ = targets(out)
    raw, expected = inputs(out, goal)
    for name in ('wrist', 'repeat'):
        changed = raw.copy()
        if name == 'wrist':
            idx = 0
            changed[idx, 0, JOINTS.index('rWrist'), 0] += .02
        else:
            shift = distances(expected[1:,0], expected[:-1,0]).max(axis=-1)
            idx = int(np.flatnonzero(shift > LIMIT)[0])+1
            changed[idx, 0] = changed[idx-1, 0]
        assert int((raw != changed).any(axis=(2,3)).sum()) == 1
        result = score(changed, expected)
        save(out / f'replay_{name}.json', dict(result, tick=idx+1, player=0, edit=name,
             source_sha256=digest((out / 'draws.jsonl').read_bytes()), points=changed[idx, 0].tolist()))
        print('R2 replay', name, 'tick', idx+1, 'within', result['within'], '/ 7200',
              'outside', result['outside'], 'repeated', result['repeated'], 'max', result['max_joint_error'],
              'RED' if not (result['pass_a'] and result['pass_b']) else 'PASS')
        assert not result['pass_a'] if name == 'wrist' else not result['pass_b']


def coverage(out, expected):
    groups = defaultdict(list)
    records = rows(out, 'pair_draws')
    assert len(records) == load(out / 'pairs.json')['samples']
    for row in records:
        groups[row['palette'], row['move'], row['player']].append(row)
    assert set(groups) == {(p,m,i) for p,m in PAIRS for i in (0,1)}
    results = []
    for p, m in sorted(PAIRS):
        arms = []
        for i in (0, 1):
            series = groups[p, m, i]
            assert series[0]['u'] == 0 and series[-1]['u'] == 1
            assert all(r['tick'] == j and r['facing_right'] == (i == 0) for j,r in enumerate(series))
            raw = np.asarray([r['points'] for r in series])
            ref = np.asarray([expected[key(r)] for r in series])
            info = track(raw, ref)
            rig = all(r['renderer'] == 'rig' for r in series)
            arms.append(dict(info, right=i==0, rig=rig))
        played = all(a['rig'] and a['moving'] and not a['outside'] and not a['repeated'] for a in arms)
        results.append(dict(palette=p, move=m, arms=arms, passed=bool(played)))
    return results


def r2(out):
    if out != BASE:
        assert not load(out / 'replay_wrist.json')['pass_a']
        assert not load(out / 'replay_repeat.json')['pass_b']
    expected, oracle_error = targets(out)
    raw, goal = inputs(out, expected)
    result = score(raw, goal)
    for p in result['fighters']:
        print('R2 player', p['player'], 'within', p['within'], '/', TICKS, 'moving', p['moving'],
              'repeated', p['repeated'], 'max', p['max_joint_error'])
    pairs = coverage(out, expected)
    played = sum(r['passed'] for r in pairs)
    result.update(pairs=pairs, rig_pairs=played, pass_c=played == 44, transport=load(out / 'match.json')['transport'],
                  renderer=load(out / 'match.json')['renderer'], tolerance=LIMIT, units='rig',
                  target='R1 Node' if out == BASE else 'Python R1 port', port_vs_node_max=oracle_error if out != BASE else None)
    result['passed'] = (result['pass_a'] and result['pass_b'] and result['pass_c']
                        and result['renderer'] == 'rig' and oracle_error <= LIMIT)
    save(out / 'r2_fresh.json', result)
    print('R2', 'PASS' if result['passed'] else 'RED', 'within', result['within'], '/ 7200',
          'repeated', result['repeated'], 'rig pairs', played, '/ 44', 'port vs Node', result['port_vs_node_max'])
    if out == BASE and result['pass_a']:
        sys.exit('STOP BASE passed R2(a)')
    return result['passed']


if __name__ == '__main__':
    task = dict(r1=r1, mutants=mutants, r2=r2)[sys.argv[1]]
    if task(setup(sys.argv[2])) is False:
        sys.exit(1)
