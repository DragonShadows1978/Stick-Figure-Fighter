"""Read PS3 poses, motion steps, turn spans, flashes, vibration and foot contacts."""
from collections import Counter, defaultdict
from itertools import groupby
import json
from math import ceil, hypot
from pathlib import Path
import subprocess
import sys

import numpy as np

from stagekit import BASE, ROOT, TICKS, digest, load, save, setup
from capture import CHARACTERS, JOINTS, SCALE, LAST, SpriteSystem, baked, xy, prepare_move
from fighter_rig import MOVES, pose_at
from game_engine import AttackType, CONFIG, FighterState, GameLoop, create_game
from sprite_system import ATTACK_TO_MOVE, STATE_TO_MOVE, attack_key_ticks


def rows(out, key='motion'):
    with (out / f'{key}.jsonl').open() as file:
        return [json.loads(line) for line in file]


def record(out):
    data = rows(out)
    assert [(d['tick'], d['player']) for d in data] == [(t, i) for t in range(1, TICKS+1) for i in range(2)]
    assert {r['renderer'] for r in data} == {load(out / 'match.json')['renderer']}
    assert all(tuple(d['joints']) == JOINTS and d['joints']['pelvis'] == [0,0] for d in data)
    if out != BASE:
        assert {d['renderer'] for d in data} == {'rig'}
        for a, b in zip(rows(BASE), data, strict=True):
            for k in ('state','game_frame','grounded','position','state_frame','attack_frame','attack',
                      'move','palette','clock_phase','facing_right','freeze','invincible'):
                assert a[k] == b[k], (b['tick'], b['player'], k, a[k], b[k])
    return data


def skeleton(move, phase, loop=None):
    pts = pose_at(move, phase, loop)
    return xy(pts[j] - pts['pelvis'] for j in JOINTS)


def points(data):
    return np.array([[row['joints'][j] for j in JOINTS] for row in data])


# Prior art — Euclid (c. 300 BCE), SFF PS2 gates (2026) point distances.
# PS3 assesses all local joints and each primary draw. Unverified — lead to check "Elements I.47".
def norm(v):
    assert np.isfinite(v).all() and v.shape[-1] == 2
    return np.hypot(v[...,0], v[...,1])


def index(array):
    return tuple(map(int, np.unravel_index(array.argmax(), array.shape)))


def m1(out, data):
    script = Path(__file__).with_name('reference.js')
    js = subprocess.run(['timeout', '30s', 'node', str(script)], input=json.dumps(JOINTS),
                        stdout=subprocess.PIPE, check=True, text=True)
    with (out / 'node.json').open('x') as stream:
        stream.write(js.stdout + '\n')
    ref = json.loads(js.stdout)
    grid = ref['grid']
    assert len({(r['move'],r['u']) for r in grid}) == len(grid) == 12 * 72
    assert Counter(r['move'] for r in grid) == {m:72 for m in MOVES}
    cache = SpriteSystem().cache
    samples = defaultdict(list)
    for r in grid:
        m, u = r['move'], r['u']
        i, t = divmod(LAST*u, 1)
        old = cache.pose('rush', m, int(i))
        if t:
            old = old.tween(cache.pose('rush', m, int(i)+1), t)
        expected = np.array(r['points'])
        dist = norm(np.array(skeleton(m, u, r['loop'])) - expected)
        sprite = norm(np.array(xy(baked(old))) - expected)
        samples[m].append(dict(phase=u, loop=r['loop'], joint=JOINTS[int(dist.argmax())],
                               error=float(dist.max()), sprite_error=float(sprite.max())))
    errors = [s['error'] for move in samples.values() for s in move]
    diagnostic = [s['sprite_error'] for move in samples.values() for s in move]
    exposed = [r for r in data if not r['blend']]
    assert exposed and {r['player'] for r in exposed} == {0,1}
    goals = np.array([skeleton(r['move'], r['phase']) for r in exposed])
    d = norm(points(exposed) - goals)
    i, j = index(d)
    worst = dict(tick=exposed[i]['tick'], player=exposed[i]['player'], joint=JOINTS[j], move=exposed[i]['move'])
    draw_out = int((d.max(axis=1) > .01).sum())
    off_clock = sum(abs(r['phase'] - r['clock_phase']) > 1e-12 for r in data if r['move'] != 'run')
    result = dict(node=ref['node'], moves=len(MOVES), samples_per_move=72, joints=JOINTS, limit=.01,
                  samples=len(errors), max_joint_error=max(errors), within=sum(e<=.01 for e in errors),
                  sprite_diagnostic_max=max(diagnostic), sprite_within=sum(e<=.01 for e in diagnostic),
                  renderer=data[0]['renderer'], drawn=len(data), blend_frames=len(data)-len(exposed),
                  non_blend=len(exposed), drawn_max_joint_error=float(d.max()), drawn_outside=draw_out,
                  drawn_within=len(exposed)-draw_out, worst_draw=worst, non_run_clock_mismatches=off_clock,
                  passed=bool(max(errors)<=.01 and draw_out == 0 and data[0]['renderer']=='rig'))
    print('M1', 'PASS' if result['passed'] else 'RED', result)
    save(out / 'm1_parity.json', dict(result, by_move=samples, reference_sha256={
        name:digest((ROOT / 'Full_Assets'/name).read_bytes()) for name in ('rig.js', 'animations.js')}))
    return result


# Prior art — SFF SpriteSystem, game_engine and PS2 capture (2026) state clocks and jump playback.
# PS3 order M2 adds all attack clocks, track-internal steps and a 60 Hz KO fallback.
def clocks():
    clock = SpriteSystem(preload=False)
    for name in CHARACTERS.values():
        state = create_game('final_destination', name, 'ZONE')
        loop = GameLoop(state, headless=True)
        f = state.fighters[0]

        def phase():
            return clock._phase(f, state.stage) / LAST

        attacks = [AttackType.JAB, *ATTACK_TO_MOVE, AttackType.NEUTRAL_SPECIAL, AttackType.SIDE_SPECIAL,
                   AttackType.UP_SPECIAL, AttackType.DOWN_SPECIAL]
        for attack in attacks:
            if attack == AttackType.DOWN_SPECIAL and name in ('RUSH','FLEX'):
                continue
            f.state = FighterState.SPECIAL if attack.name.endswith('SPECIAL') else FighterState.ATTACKING
            a = f.current_attack = f.get_attack_data(attack) or loop._get_attack_data(attack)
            series = []
            for t in range(a.total_frames):
                f.attack_frame = t
                series.append(phase())
            assert series[0] == 0 and series[-1] == 1
            yield clock._resolve_state(f)[0], f'{name} {attack.name}', series, attack_key_ticks(a)
        f.current_attack = None
        f.attack_frame = 0
        for speed in ('walk_speed', 'run_speed'):
            du = getattr(f.stats, speed)/stride()
            yield 'run', f'{name} distance {speed}', [i*du for i in range(ceil(1/du)+1)], None
        for double in (False, True):
            state = create_game('final_destination', name, 'ZONE')
            loop = GameLoop(state, headless=True)
            f = state.fighters[0]
            prepare_move(f, 'jump', loop)
            if double:
                f.can_double_jump = False
                f.velocity.y = -f.stats.double_jump_force
            series = [phase()]
            while not f.grounded:
                assert loop.step() and len(series) < 180
                series.append(phase())
            yield 'jump', f'{name} {"double" if double else "single"} jump to contact', series, None
    for status, (move, looping, ticks) in STATE_TO_MOVE.items():
        if move in ('jump','jab','roundhouse'):
            continue
        f.state = status
        f.current_attack = None
        series = []
        for i in range(LAST*ticks+1):
            f.state_frame = i
            series.append(phase())
        yield move, status.name, series, None
    n = round(MOVES['ko']['duration'] * CONFIG.target_fps / 1000)
    yield 'ko', 'unmapped authored duration at game rate', [t/n for t in range(n+1)], None


def stride():
    a, b = pose_at('run', 0.), pose_at('run', .5)
    return SCALE * sum(abs(a[j].real - b[j].real) for j in ('lAnkle','rAnkle'))


def threshold(out):
    clocks_by_move = defaultdict(list)
    for m, source, series, keys in clocks():
        rig = np.array([skeleton(m, u) for u in series])
        d = norm(np.diff(rig, axis=0))
        t, j = index(d)
        clocks_by_move[m].append(dict(source=source, phases=series, keys=keys, step=float(d.max()),
                                      joint=JOINTS[j], ticks=[t,t+1], phase_pair=series[t:t+2]))
    assert clocks_by_move.keys() == MOVES.keys() and len(MOVES) == 12
    peak = {m:max(tracks, key=lambda x: x['step']) for m,tracks in clocks_by_move.items()}
    move = max(peak, key=lambda m: peak[m]['step'])
    winner = {k:v for k,v in peak[move].items() if k != 'phases'}
    T = winner['step']
    result = dict(T=T, move=move, winner=winner, stride_pixels=stride(), by_move={m:p['step'] for m,p in peak.items()},
                  clocks=clocks_by_move)
    print('M2 T', T, move, winner, result['by_move'])
    save(out / 'tracks.json', result)
    if out != BASE:
        assert load(out / 'tracks.json') == load(BASE / 'tracks.json')
    return T


# Prior art — SFF PS3 order M2–M4 (2026). PS3 reads consecutive frames per player and stores witnesses.
# No prior art known to me for these exact readers.
def m2(data, T):
    raw = points(data).reshape(TICKS,2,len(JOINTS),2)
    step = norm(np.diff(raw, axis=0))
    projected = raw.copy()
    projected[...,0] *= np.array([r['facing_scale'] for r in data]).reshape(TICKS,2,1)
    rendered = norm(np.diff(projected, axis=0))
    t, i, j = index(step)
    blend = []
    for player in range(2):
        for active, group in groupby(data[player::2], key=lambda r:bool(r['blend'])):
            if active:
                times = [r['tick'] for r in group]
                blend.append(dict(player=player, begin=times[0], end=times[-1], length=len(times)))
    long = sum(b['length']>8 for b in blend)
    over = int((step>T).any(axis=2).sum())
    return dict(fighter_frames=len(data), transitions=step.shape[0]*2, T=T, max_step=float(step.max()),
                over_T=over, joint_steps_over_T=int((step>T).sum()), projected_max_step=float(rendered.max()),
                projected_over_T=int((rendered>T).any(axis=2).sum()),
                worst=dict(player=i, joint=JOINTS[j], ticks=[t+1,t+2],
                           moves=[data[2*t+i]['move'],data[2*t+2+i]['move']]),
                windows=len(blend), blend_frames=sum(b['length'] for b in blend), over_8=long,
                max_blend=max((b['length'] for b in blend),default=0), passed=not over and not long, detail=blend)


def m3(data):
    turns, aborted, unfinished = [], [], []
    flips = instant = 0
    for i in range(2):
        seq = data[i::2]
        endpoint = seq[0]['facing_scale']
        last = 1
        assert abs(endpoint) == 1
        for a,b in zip(seq,seq[1:]):
            s = b['facing_scale']
            assert -1 <= s <= 1
            instant += int(abs(s - a['facing_scale']) == 2)
            flips += int(a['facing_right'] != b['facing_right'])
            if abs(s) == 1:
                span = b['tick'] - last
                if s != endpoint or span>1:
                    (turns if s != endpoint else aborted).append(dict(player=i, start=last,
                        end=b['tick'], span=span, source=endpoint, target=s))
                last, endpoint = b['tick'], s
        if last != TICKS:
            unfinished.append(dict(player=i, start=last, end=TICKS))
    short = sum(t['span']<3 for t in turns)
    return dict(fighter_frames=len(data), input_flips=flips, turns=len(turns), instant=instant,
                under_3=short, minimum=min((t['span'] for t in turns), default=None),
                spans=Counter(t['span'] for t in turns), reversals=aborted, incomplete=unfinished,
                passed=bool(turns and not instant and not short), detail=turns)


def m4(data):
    def values(k):
        return np.array([r[k] for r in data], dtype=float).reshape(TICKS, 2, -1)
    tint, opacity, shake = map(values, ('tint','opacity','shake'))
    assert np.isfinite(tint).all() and np.isfinite(opacity).all()
    assert np.all((tint >= 0) & (tint <= 1)) and np.all((opacity>=0) & (opacity<=1))
    dt = np.abs(np.diff(tint, axis=0)).max(axis=2)
    dw = np.abs(np.diff(tint.sum(axis=2), axis=0))
    da = np.abs(np.diff(opacity, axis=0)).max(axis=2)
    ds = norm(np.diff(shake, axis=0))
    dc = np.maximum(np.maximum(dt,da),dw)
    bright, jitter = int((dc>.25).sum()), int((ds>3).sum())
    return dict(fighter_frames=len(data), max_tint=float(dt.max()), max_weight=float(dw.max()),
                max_opacity=float(da.max()), max_flash=float(dc.max()), max_shake_px=float(ds.max()),
                flash_over_quarter=bright, shake_over_3=jitter, tinted_frames=int((tint.max(axis=2)>0).sum()),
                shaken_frames=int((norm(shake)>0).sum()), peak_weight=float(tint.sum(axis=2).max()),
                peak_offset_px=float(norm(shake).max()), flash_peak_tick=index(dc)[0]+2,
                shake_peak_tick=index(ds)[0]+2, passed=not bright and not jitter)


# Prior art — SFF rig.js (2026) ankle and toe contacts, PS3 M5 ground-distance rule.
# PS3 uses the lower projected contact and logs side changes. No prior art known to me for this exact selection.
def m5(data):
    def support(row):
        return max(('lAnkle','lToe','rAnkle','rToe'),key=lambda name: row['joints'][name][1])

    def world(r, joint):
        origin = r['anchor'][0] - r['camera'][0] - r['shake'][0]
        return origin + SCALE * r['facing_scale'] * r['joints'][joint][0]

    def stats(seq):
        return dict(count=len(seq), mean_px=float(np.mean(seq)), median_px=float(np.median(seq)),
                    max_px=max(seq), total_px=sum(seq)) if seq else dict(count=0)
    samples, walking, switched, advances = [], [], 0, []
    for player in range(2):
        seq = data[player::2]
        for a, b in zip(seq, seq[1:]):
            if not (a['grounded'] and b['grounded'] and b['move']=='run'):
                continue
            foot, prev = support(b), support(a)
            slip = abs(world(b, foot)-world(a, foot))
            walking.append(slip)
            if a['move'] != 'run':
                continue
            traveled = abs(b['position'][0] - a['position'][0])
            actual = (b['phase']-a['phase']) % 1
            error = abs(actual - traveled / stride())
            advances.append(min(error, abs(1-error)))
            if foot[0] != prev[0]:
                switched += 1
                continue
            samples.append(dict(tick=b['tick'], player=player, slip_px=slip, stance=foot, travel_px=traveled,
                                advance=actual, expected=traveled/stride(), facing=b['facing_scale']))
    return dict(stride_pixels=stride(), locomotion_frames=sum(r['move']=='run' for r in data),
                consecutive_ground=len(advances), max_phase_error=max(advances, default=None),
                support_changes=switched, stance_slip=stats([r['slip_px'] for r in samples]),
                all_entries_including_switches=stats(walking), detail=samples)


def show(name, result):
    print(name, 'PASS' if result.get('passed') else 'RED' if 'passed' in result else 'diagnostic',
          {k:v for k,v in result.items() if k not in ('detail','reversals','incomplete')}, flush=True)


# Prior art — DeMillo, Lipton and Sayward (1978), PS3 L41 (2026) motion replays.
# PS3 changes independent records at a single draw. Unverified — lead to check "Hints on test data selection".
def mutants(out, data, T):
    source = digest((out / 'motion.jsonl').read_bytes())
    for name, read in (('m2', lambda v:m2(v,T)),('m3',m3),('m4',m4)):
        changed = data.copy()
        if name=='m2':
            i = 2
            row = changed[i] = json.loads(json.dumps(data[i]))
            p, q = data[i-2]['joints']['rWrist'], row['joints']['rWrist']
            dx, dy = q[0]-p[0],q[1]-p[1]
            if not (dx or dy):
                dx = 1.
            mag = hypot(dx,dy)
            q[0] += (T+1)*dx/mag
            q[1] += (T+1)*dy/mag
        elif name=='m3':
            i = next(i for i in range(2,len(data)) if abs(data[i-2]['facing_scale'])==1
                     and data[i]['facing_scale'] != data[i-2]['facing_scale']
                     and any(d['facing_scale']==-data[i-2]['facing_scale'] for d in data[i:i+32:2]))
            row = changed[i] = dict(data[i], facing_scale=-data[i-2]['facing_scale'])
        else:
            i = next(i for i in range(2,len(data)) if sum(data[i-2]['tint']) == sum(data[i]['tint']) == 0)
            row = changed[i] = dict(data[i], tint=[.5,0.,0.])
        assert sum(a!=b for a,b in zip(data,changed,strict=True))==1
        result = read(changed)
        show('REPLAY '+name.upper(), result)
        save(out / f'replay_{name}.json', dict(result, source_sha256=source, replacement=row))
        assert not result['passed']
    assert digest((out / 'motion.jsonl').read_bytes())==source


def run(out):
    data = record(out)
    parity = m1(out,data)
    T = threshold(out)
    if out != BASE:
        mutants(out,data,T)
    passed = parity['passed']
    for name, result in (('m2',m2(data,T)), ('m3',m3(data)), ('m4',m4(data)), ('m5',m5(data))):
        show(name.upper(),result)
        save(out / f'{name}.json', result)
        if out==BASE and result.get('passed'):
            sys.exit('STOP unexpected BASE pass '+name)
        passed &= result.get('passed', True)
    return passed


if __name__ == '__main__':
    if not run(setup(sys.argv[1])):
        sys.exit(1)
