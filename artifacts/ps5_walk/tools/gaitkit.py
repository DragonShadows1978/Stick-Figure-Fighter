"""PS5_G joint reader, contact detector and seeded-match recorder."""
from contextlib import contextmanager
import json
from math import atan2, degrees, hypot
import sys

import numpy as np

from stagekit import BASE, ROOT, SIZE, TICKS, digest, launch, load, mode, png, save, setup
import fighter_art
from fighter_rig import pose_at
from game_engine import FighterState
from sprite_system import LAST, SCALE, SpriteSystem, foot_line
from match import Driver

SOLE = 5.
TOUCH = .5
JOINTS = ('pelvis', 'shoulderMid', 'neckEnd', 'headCenter', 'lShoulder', 'rShoulder', 'lHip', 'rHip',
          'lElbow', 'lWrist', 'rElbow', 'rWrist', 'lKnee', 'lAnkle', 'lToe', 'rKnee', 'rAnkle', 'rToe')
UPPER = ('shoulderMid', 'neckEnd', 'headCenter', 'lShoulder', 'rShoulder', 'lElbow', 'lWrist', 'rElbow', 'rWrist')
ATTACKS = (FighterState.ATTACKING.name, FighterState.SPECIAL.name)


# Prior art: SFF PS3 capture.observe (2026), which taps FighterArt.draw. PS5_G taps the Figure points the
# painter actually strokes, so any pose source is read the same way.
@contextmanager
def observe(r):
    clock = SpriteSystem(preload=False)
    art = type(r.rig)
    paint, figure = art.paint, fighter_art.Figure
    pending = []
    current = {}

    def tap_paint(self, canvas, f, stage, freeze, camera, dx, dy, alpha, ghost, color):
        current.update(f=f, ghost=ghost, camera=camera)
        return paint(self, canvas, f, stage, freeze, camera, dx, dy, alpha, ghost, color)

    def tap_figure(canvas, inks, points, facing):
        if not current.get('ghost', True):
            f = current['f']
            actor = r.rig.players[f.player_id]
            pending.append((f, dict(points), facing, actor.frame, current['camera']))
        return figure(canvas, inks, points, facing)

    def collect(state, tick):
        rows = []
        assert len(pending) == len(state.fighters) == 2, len(pending)
        for f, points, facing, frame, camera in pending:
            sx, sy = camera
            move = clock._resolve_state(f)[0]
            u = clock._phase(f, state.stage) / LAST
            world = {k: [points[k].real - sx, points[k].imag - sy] for k in JOINTS}
            rows.append(dict(tick=tick, player=f.player_id, character=f.stats.character_type
                             if isinstance(f.stats.character_type, str) else f.stats.character_type.name,
                             state=f.state.name, grounded=bool(f.grounded),
                             ground=foot_line(f, state.stage) if f.grounded else None,
                             position=list(f.position.to_tuple()), velocity=[f.velocity.x, f.velocity.y],
                             attack=f.current_attack.attack_type.name if f.current_attack else None,
                             move=move, clock_phase=u, frame_move=frame.move, phase=frame.phase,
                             blend=frame.blend, facing=facing, facing_right=f.facing_right,
                             freeze=state.hit_freeze_frames, shake=list(frame.shake), plant=frame.plant,
                             game_frame=state.frame, joints=world))
        pending.clear()
        return rows

    art.paint = tap_paint
    fighter_art.Figure = tap_figure
    try:
        yield collect
    finally:
        art.paint = paint
        fighter_art.Figure = figure


def record_match(out, options, stills=(), hashes=True):
    with launch(**options) as (game, screen):
        r = game.renderer
        driver = Driver(game.game_loop)
        driver.attach(game)
        flip = r.flip
        frames = []
        shots = out / 'stills'
        shots.mkdir(exist_ok=True)
        with (out / 'joints.jsonl').open('x') as data, observe(r) as collect:
            def present():
                flip()
                tick = len(frames) + 1
                image = screen.front(r) if hashes or tick in stills else None
                for row in collect(game.game_state, tick):
                    data.write(json.dumps(row, allow_nan=False, separators=(',', ':')) + '\n')
                frames.append(digest(image) if image is not None else None)
                if tick in stills:
                    png(shots / f'{tick:04}.png', image)

            r.flip = present
            for _ in range(TICKS):
                game._match_tick()
        meta = dict(driver.record(), renderer=mode(r), pose_source=type(next(iter(r.rig.players.values()))).__name__,
                    transport=screen.kind, frames=len(frames))
        save(out / 'match.json', dict(meta, frame_bgrx_sha256=frames))
        assert len(frames) == TICKS
        if out != BASE:
            assert meta['actions_sha256'] == load(BASE / 'match.json')['actions_sha256']
        return meta


def load_rows(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    tracks = {}
    for row in rows:
        row['joints'] = {k: complex(*v) for k, v in row['joints'].items()}
        tracks.setdefault(row['player'], []).append(row)
    return tracks


def same_match(a, b):
    return b['tick'] == a['tick'] + 1 and b.get('game_frame', 0) >= a.get('game_frame', 0)


def touching(row, side):
    if not row['grounded'] or row['ground'] is None:
        return False
    j = row['joints']
    low = max(j[side + 'Ankle'].imag, j[side + 'Toe'].imag) + SOLE
    return abs(low - row['ground']) <= TOUCH


def contacts(track):
    found = []
    for side in 'lr':
        run = None
        for i, row in enumerate(track):
            on = touching(row, side)
            if on and run is not None and same_match(track[i-1], row):
                run['frames'].append(i)
                continue
            if run is not None:
                found.append(run)
                run = None
            if on:
                run = dict(side=side, frames=[i])
        if run is not None:
            found.append(run)
    for c in found:
        start = track[c['frames'][0]]['joints'][c['side'] + 'Ankle']
        c['drift'] = max(abs(track[i]['joints'][c['side'] + 'Ankle'] - start) for i in c['frames'])
        c['start_tick'] = track[c['frames'][0]]['tick']
        c['states'] = sorted({track[i]['state'] for i in c['frames']})
    return found


def planted_index(track, found):
    held = [set() for _ in track]
    for n, c in enumerate(found):
        for i in c['frames']:
            held[i].add(n)
    return held


# Prior art: Kovar, Schreiner & Gleicher (2002) footskate constraints (a planted foot keeps its world
# position). PS5_G reads planted feet from the painted ankle and the ground line. Unverified, lead to check
# "footskate cleanup motion capture 2002".
def w2(track, teleport=60.):
    found = contacts(track)
    held = planted_index(track, found)
    travel = planted = 0.
    by_state = {}
    skipped = 0
    for i in range(1, len(track)):
        a, b = track[i-1], track[i]
        if not (a['grounded'] and b['grounded']) or not same_match(a, b):
            continue
        step = abs(b['joints']['pelvis'].real - a['joints']['pelvis'].real)
        if step > teleport:
            skipped += 1
            continue
        travel += step
        ok = bool(held[i-1] & held[i])
        planted += step * ok
        s = by_state.setdefault(b['state'], [0., 0.])
        s[0] += step
        s[1] += step * (not ok)
    drifts = [c['drift'] for c in found]
    worst = max(found, key=lambda c: c['drift']) if found else None
    return dict(contacts=len(found), max_drift_px=max(drifts, default=0.),
                over_1px=sum(d > 1 for d in drifts), worst=worst and dict(side=worst['side'],
                start_tick=worst['start_tick'], frames=len(worst['frames']), states=worst['states'],
                drift=worst['drift']),
                travel_px=travel, planted_travel_px=planted, planted_share=planted / travel if travel else 1.,
                unplanted_by_state={k: v[1] for k, v in by_state.items() if v[1]},
                travel_by_state={k: v[0] for k, v in by_state.items()}, teleports_skipped=skipped)


def natural(track):
    found = [c for c in contacts(track)]
    rows = []
    for c in found:
        frames = [i for i in c['frames'] if track[i]['state'] in ('WALKING', 'RUNNING')]
        if not frames:
            continue
        runs, cur = [], [frames[0]]
        for i in frames[1:]:
            if i == cur[-1] + 1:
                cur.append(i)
            else:
                runs.append(cur)
                cur = [i]
        runs.append(cur)
        for run in runs:
            start = track[run[0]]['joints'][c['side'] + 'Ankle']
            drift = max(abs(track[i]['joints'][c['side'] + 'Ankle'] - start) for i in run)
            steady = [i for i in run if not track[i]['blend']]
            sdrift = 0.
            if steady:
                s0 = track[steady[0]]['joints'][c['side'] + 'Ankle']
                sdrift = max(abs(track[i]['joints'][c['side'] + 'Ankle'] - s0) for i in steady)
            rows.append(dict(side=c['side'], tick=track[run[0]]['tick'], frames=len(run), drift=drift,
                             unblended_frames=len(steady), unblended_drift=sdrift))
    return rows


def signed_bend(a, b, c, facing):
    u, v = b - a, c - b
    return degrees(atan2(u.real * v.imag - u.imag * v.real, u.real * v.real + u.imag * v.imag)) * (1 if facing > 0 else -1)


def w1(track):
    bad = []
    low = {'knee': 999., 'elbow': 999.}
    for row in track:
        j, f = row['joints'], row['facing']
        for side in 'lr':
            knee = signed_bend(j[side + 'Hip'], j[side + 'Knee'], j[side + 'Ankle'], f)
            elbow = signed_bend(j[side + 'Shoulder'], j[side + 'Elbow'], j[side + 'Wrist'], f)
            low['knee'] = min(low['knee'], knee)
            low['elbow'] = min(low['elbow'], elbow)
            for name, value in (('knee', knee), ('elbow', elbow)):
                if value < -1e-9:
                    bad.append(dict(tick=row['tick'], player=row['player'], joint=side + name, deg=value,
                                    state=row['state'], move=row['frame_move']))
    return bad, low


def w5(track, tol=.01):
    checked = 0
    worst = 0.
    fails = []
    for row in track:
        if row['state'] not in ATTACKS or row['blend']:
            continue
        j, f = row['joints'], row['facing']
        ref = pose_at(row['move'], row['clock_phase'])
        p = j['pelvis']
        err = 0.
        for k in UPPER:
            d = j[k] - p
            rel = complex(d.real / (SCALE * f), d.imag / SCALE)
            err = max(err, abs(rel - (ref[k] - ref['pelvis'])))
        checked += 1
        worst = max(worst, err)
        if err > tol:
            fails.append(dict(tick=row['tick'], player=row['player'], move=row['move'], err=err))
    return dict(checked=checked, max_err=worst, over=len(fails), first=fails[:5])


def knee_flex(j, side):
    a, b, c = j[side + 'Hip'], j[side + 'Knee'], j[side + 'Ankle']
    u, v = a - b, c - b
    inner = degrees(atan2(abs(u.real * v.imag - u.imag * v.real), u.real * v.real + u.imag * v.imag))
    return 180. - inner


def lean(j, facing):
    d = j['shoulderMid'] - j['pelvis']
    return degrees(atan2(d.real, -d.imag)) * (1 if facing > 0 else -1)


# Prior art: gait-analysis conventions (Perry 1992, "Gait Analysis") for vertical COM excursion, stance
# knee flexion and arm-leg counter-phase; cross-spectrum phase at the stride frequency (Bendat & Piersol
# 1971). PS5_G's segmenting and readings are its own. Unverified, lead to check "Perry gait analysis
# arm swing phase", "cross spectral phase".
def w3_segment(track, lo, hi, side='l'):
    seg = track[lo:hi]
    found = [c for c in contacts(seg)]
    touch = sorted(c['frames'][0] for c in found if c['frames'][0] > 0)
    py = np.array([r['joints']['pelvis'].imag for r in seg])
    bobs = [float(py[a:b+1].max() - py[a:b+1].min()) for a, b in zip(touch, touch[1:]) if b - a >= 3]
    knees = []
    for c in found:
        if len(c['frames']) >= 3 and c['frames'][0] > 0 and c['frames'][-1] < len(seg) - 1:
            vals = [knee_flex(seg[i]['joints'], c['side']) for i in c['frames']]
            knees.append(max(vals) - min(vals))
    sign = np.array([1 if r['facing'] > 0 else -1 for r in seg])
    arm = np.array([(r['joints'][side + 'Wrist'] - r['joints'][side + 'Shoulder']).real for r in seg]) * sign
    leg = np.array([(r['joints'][side + 'Ankle'] - r['joints'][side + 'Hip']).real for r in seg]) * sign
    phase = None
    if len(seg) >= 16 and leg.std() > .5 and arm.std() > .2:
        A = np.fft.rfft(arm - arm.mean())
        L = np.fft.rfft(leg - leg.mean())
        k = int(np.argmax(np.abs(L[1:]))) + 1
        phase = float(degrees(np.angle(A[k] * np.conj(L[k]))) % 360)
    x = np.array([r['joints']['pelvis'].real for r in seg])
    tilt = np.array([lean(r['joints'], r['facing']) for r in seg])
    return dict(frames=len(seg), steps=len(bobs), bob_px=float(np.median(bobs)) if bobs else None,
                stance_knee_range_deg=float(np.median(knees)) if knees else None,
                arm_leg_phase_deg=phase, lean_deg=float(tilt.mean()),
                speed_px=float(np.abs(np.diff(x)).mean()) if len(x) > 1 else 0.)


def lean_vs_accel(track):
    xs, ts = [], []
    for i in range(2, len(track)):
        a, b, c = track[i-2:i+1]
        if not (a['grounded'] and b['grounded'] and c['grounded']) or c['tick'] != a['tick'] + 2:
            continue
        if c['state'] in ATTACKS or b['state'] in ATTACKS:
            continue
        acc = c['joints']['pelvis'].real - 2 * b['joints']['pelvis'].real + a['joints']['pelvis'].real
        if abs(acc) > 20:
            continue
        sign = 1 if c['facing'] > 0 else -1
        xs.append(acc * sign)
        ts.append(lean(c['joints'], c['facing']))
    xs, ts = np.array(xs), np.array(ts)
    if len(xs) < 10 or xs.std() == 0:
        return dict(samples=len(xs))
    slope = float(np.polyfit(xs, ts, 1)[0])
    corr = float(np.corrcoef(xs, ts)[0, 1]) if ts.std() else 0.
    return dict(samples=len(xs), slope_deg_per_px_tick2=slope, pearson_r=corr,
                lean_accel_deg=float(ts[xs > .3].mean()) if (xs > .3).any() else None,
                lean_decel_deg=float(ts[xs < -.3].mean()) if (xs < -.3).any() else None,
                lean_steady_deg=float(ts[abs(xs) <= .3].mean()) if (abs(xs) <= .3).any() else None)


def walking_segments(track, states=('WALKING', 'RUNNING'), minimum=16):
    segs, start = [], None
    for i, row in enumerate(track + [None]):
        ok = row is not None and row['grounded'] and row['state'] in states and \
            (start is None or row['tick'] == track[i-1]['tick'] + 1)
        if ok and start is None:
            start = i
        elif not ok and start is not None:
            if i - start >= minimum:
                segs.append((start, i))
            start = None
            if row is not None and row['grounded'] and row['state'] in states:
                start = i
    return segs


def summarize(path):
    tracks = load_rows(path)
    out = dict(w1={}, w2={}, w3={}, w5={}, natural={})
    for player, track in tracks.items():
        name = f"P{player + 1}_{track[0]['character']}"
        bad, low = w1(track)
        out['w1'][name] = dict(frames=len(track), checks=4 * len(track), violations=len(bad),
                               min_knee_deg=low['knee'], min_elbow_deg=low['elbow'], first=bad[:5])
        out['w2'][name] = w2(track)
        nat = natural(track)
        out['natural'][name] = dict(runs=len(nat), max_drift_px=max((r['drift'] for r in nat), default=0.),
                                    max_unblended_drift_px=max((r['unblended_drift'] for r in nat), default=0.),
                                    over_1px=sum(r['drift'] > 1 for r in nat),
                                    unblended_over_1px=sum(r['unblended_drift'] > 1 for r in nat), rows=nat)
        segs = [w3_segment(track, a, b) for a, b in walking_segments(track)]
        out['w3'][name] = dict(segments=segs, lean_vs_accel=lean_vs_accel(track))
        out['w5'][name] = w5(track)
    return out


if __name__ == '__main__':
    task, folder = sys.argv[1:3]
    out = setup(folder)
    if task == 'record':
        options = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        stills = (1, 300, 600, 1200, 1800, 2400, 3000, 3600)
        print('RECORD', record_match(out, options, stills=stills))
    elif task == 'summary':
        result = summarize(out / 'joints.jsonl')
        save(out / 'readings.json', result)
        for name in result['w2']:
            a, b, n = result['w1'][name], result['w2'][name], result['natural'][name]
            print(name, 'W1 violations', a['violations'], 'of', a['checks'], 'min knee', round(a['min_knee_deg'], 3),
                  'min elbow', round(a['min_elbow_deg'], 3))
            print(name, 'W2 contacts', b['contacts'], 'max drift', round(b['max_drift_px'], 4), 'over 1px',
                  b['over_1px'], 'planted share', round(b['planted_share'], 5), 'travel', round(b['travel_px'], 1))
            print(name, 'natural WALK/RUN runs', n['runs'], 'max drift', round(n['max_drift_px'], 4),
                  'unblended max', round(n['max_unblended_drift_px'], 4))
            print(name, 'W5', result['w5'][name]['checked'], 'max err', result['w5'][name]['max_err'],
                  'over', result['w5'][name]['over'])
            print(name, 'W3 lean', result['w3'][name]['lean_vs_accel'])
    else:
        raise ValueError(task)
