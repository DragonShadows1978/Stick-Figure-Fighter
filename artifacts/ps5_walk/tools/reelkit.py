"""PS5_G reel readings: W3 weight metrics per character and speed, W4 start/stop/turn events."""
import json
import sys

import numpy as np

from stagekit import save, setup
from gaitkit import contacts, lean, lean_vs_accel, load_rows, touching, w1, w2, w3_segment
from reel import SCRIPT

STEADY = {'walk': (('start_walk_right', 30, 90), ('turn_walk_left', 30, 70)), 'run': (('run_right', 15, 60),)}
STILL = .05


def by_section(track):
    out = {}
    for i, row in enumerate(track):
        out.setdefault(row['section'], []).append(i)
    return out


def steady(track, idx, speed):
    segs = []
    for label, lo, hi in STEADY[speed]:
        picks = [i for i in idx if track[i]['label'] == label and lo <= track[i]['local'] < hi]
        runs, cur = [], []
        for i in picks:
            if cur and i != cur[-1] + 1:
                runs.append(cur)
                cur = []
            cur.append(i)
        if cur:
            runs.append(cur)
        segs += [(r[0], r[-1] + 1) for r in runs if len(r) >= 16]
    return segs


def merge(readings):
    keys = ('bob_px', 'stance_knee_range_deg', 'arm_leg_phase_deg', 'lean_deg', 'speed_px')
    out = {}
    for k in keys:
        vals = [r[k] for r in readings if r[k] is not None]
        out[k] = float(np.median(vals)) if vals else None
    out['steps'] = sum(r['steps'] for r in readings)
    out['frames'] = sum(r['frames'] for r in readings)
    return out


def x(row):
    return row['position'][0]


def first_lift(track, t0, end):
    for i in range(t0, end):
        for side in 'lr':
            if touching(track[i-1], side) and not touching(track[i], side):
                return i
    return None


# Prior art: gait initiation (anticipatory postural adjustment, Crenna & Frigo 1991) and PS3 M3's turn
# frames (SFF 2026). PS5_G's per-event tests are its own. Unverified, lead to check "anticipatory postural
# adjustments gait initiation".
def events(track, idx):
    rows = []
    lo, hi = idx[0], idx[-1] + 1
    moving = [abs(x(track[i]) - x(track[i-1])) > STILL if i > lo else False for i in range(lo, hi)]
    for k in range(lo + 10, hi):
        i = k - lo
        if moving[i] and not any(moving[i-10:i]):
            direction = 1 if x(track[k]) > x(track[k-1]) else -1
            lift = first_lift(track, k, min(hi, k + 40))
            both = lift is not None and all(touching(track[j], s) for j in range(k - 1, lift) for s in 'lr')
            shift = lift is not None and (track[lift-1]['joints']['pelvis'].real - track[k-1]['joints']['pelvis'].real) * direction
            tilt = lift is not None and (lean(track[lift-1]['joints'], 1) - lean(track[k-1]['joints'], 1)) * direction
            ok = bool(lift is not None and lift - k >= 2 and both and shift >= 2 and tilt >= 1)
            rows.append(dict(kind='start', tick=track[k]['tick'], label=track[k]['label'], first_lift=lift and track[lift]['tick'],
                             frames_before_lift=lift and lift - k, feet_down=both, pelvis_shift_px=shift or 0.,
                             lean_change_deg=tilt or 0., passed=ok))
        if i >= 10 and not moving[i] and all(moving[i-10:i]) and not any(moving[i:i+10]):
            nxt = next((j for j in range(k, hi) if moving[j - lo]), hi)
            downs = [j for j in range(max(lo + 1, k - 40), nxt) for s in 'lr'
                     if touching(track[j], s) and not touching(track[j-1], s)]
            last = max(downs) if downs else None
            ok = last is not None and abs(last - k) <= 12
            rows.append(dict(kind='stop', tick=track[k]['tick'], label=track[k]['label'],
                             final_plant=last and track[last]['tick'], plant_offset=None if last is None else last - k,
                             passed=bool(ok)))
        if k > lo and track[k]['facing_right'] != track[k-1]['facing_right']:
            goal = 1 if track[k]['facing_right'] else -1
            end = next((j for j in range(k, min(hi, k + 30)) if track[j]['facing'] == goal), None)
            start = k - 1
            frames = None if end is None else end - start
            held = False
            if end is not None:
                for s in 'lr':
                    if all(touching(track[j], s) for j in range(start, end + 1)):
                        drift = max(abs(track[j]['joints'][s + 'Ankle'] - track[start]['joints'][s + 'Ankle'])
                                    for j in range(start, end + 1))
                        held = held or drift <= 1
            ok = frames is not None and frames >= 3 and held
            rows.append(dict(kind='turn', tick=track[k]['tick'], label=track[k]['label'], frames=frames,
                             pivot_foot_planted=held, passed=bool(ok)))
    return rows


def summarize(path):
    tracks = load_rows(path)
    track = tracks[0]
    out = dict(w3={}, w4={}, w2_reel={}, w1_reel={})
    for name, idx in by_section(track).items():
        seg = [track[i] for i in idx]
        out['w3'][name] = {speed: merge([w3_segment(track, a, b) for a, b in steady(track, idx, speed)])
                           for speed in STEADY}
        out['w3'][name]['lean_vs_accel'] = lean_vs_accel(seg)
        out['w4'][name] = events(track, idx)
        out['w2_reel'][name] = w2(seg)
        bad, low = w1(seg)
        out['w1_reel'][name] = dict(violations=len(bad), min_knee=low['knee'], min_elbow=low['elbow'])
    return out


if __name__ == '__main__':
    out = setup(sys.argv[1])
    result = summarize(out / 'reel_joints.jsonl')
    save(out / 'reel_readings.json', result)
    for name in result['w3']:
        print(name, 'walk', result['w3'][name]['walk'])
        print(name, 'run', result['w3'][name]['run'])
        print(name, 'lean', result['w3'][name]['lean_vs_accel'])
        ev = result['w4'][name]
        print(name, 'W4', {k: f"{sum(e['passed'] for e in ev if e['kind'] == k)}/{sum(e['kind'] == k for e in ev)}"
                           for k in ('start', 'stop', 'turn')})
        w = result['w2_reel'][name]
        print(name, 'reel W2 max drift', round(w['max_drift_px'], 3), 'share', round(w['planted_share'], 4),
              'W1', result['w1_reel'][name])
