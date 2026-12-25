"""PS5_I: gather PS5_G's readings and the merged readings into w1/w2/w4/w5 files, clip sha256s and build checks."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'artifacts/ps5_final'
OLD = ROOT / 'artifacts/ps5_walk'


def load(p):
    return json.loads(Path(p).read_text())


def save(name, record):
    with (OUT / name).open('x') as f:
        json.dump(record, f, allow_nan=False, indent=2)
        f.write('\n')


def file_sha(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def count(events, kind):
    return dict(passed=sum(e['passed'] for e in events if e['kind'] == kind), total=sum(e['kind'] == kind for e in events))


def main():
    old_m, new_m = load(OLD / 'final/readings.json'), load(OUT / 'proposed/match/readings.json')
    cur_m = load(OUT / 'current/match/readings.json')
    old_r, new_r = load(OLD / 'final/reel/reel_readings.json'), load(OUT / 'proposed/reel/reel_readings.json')
    src = dict(ps5g_match='artifacts/ps5_walk/final/readings.json', merged_match='proposed/match/readings.json',
               current_2ac8a88_match='current/match/readings.json', ps5g_reel='artifacts/ps5_walk/final/reel/reel_readings.json',
               merged_reel='proposed/reel/reel_readings.json')
    save('w1.json', dict(rule='PS5_G W1 (gaitkit.w1): signed knee and elbow bend per drawn frame, violation < 0', sources=src,
                         ps5g=old_m['w1'], merged=new_m['w1'], current_2ac8a88=cur_m['w1'],
                         ps5g_reel=old_r['w1_reel'], merged_reel=new_r['w1_reel']))
    save('w2_contacts.json', dict(rule='PS5_G W2 (gaitkit.w2): every contact drifts <= 1 px; planted share >= 0.95 per fighter',
                                  sources=src, ps5g=old_m['w2'], merged=new_m['w2'], current_2ac8a88=cur_m['w2'],
                                  natural_family_merged=new_m['natural'], ps5g_reel=old_r['w2_reel'], merged_reel=new_r['w2_reel']))
    summary = {c: dict(ps5g={k: count(old_r['w4'][c], k) for k in ('start', 'stop', 'turn')},
                       merged={k: count(new_r['w4'][c], k) for k in ('start', 'stop', 'turn')},
                       merged_failed=[e for e in new_r['w4'][c] if not e['passed']]) for c in new_r['w4']}
    save('w4_events.json', dict(rule='PS5_G W4 (reelkit.events): starts shift weight, stops plant within 12 frames, turns pivot >= 3 frames',
                                sources=src, summary=summary, ps5g=old_r['w4'], merged=new_r['w4']))
    save('w5_upper_body.json', dict(rule='PS5_G W5 (gaitkit.w5): unblended attack frames, upper joints vs pose_at within 0.01 rig units',
                                    sources=src, ps5g=old_m['w5'], merged=new_m['w5'], current_2ac8a88=cur_m['w5']))
    cur_side = load(OUT / 'clips_work/current_match_side.json')['hashes']['full']
    cur_reel = load(OUT / 'clips_work/current_reel_side.json')['hashes']['full']
    g_base = load(OLD / 'baseline/match.json')['frame_bgrx_sha256']
    g_reel = load(OLD / 'baseline/reel_v2/reel.json')['frame_bgrx_sha256']
    checks = dict(
        current_match_frames_equal_to_ps5g_baseline=sum(a == b for a, b in zip(cur_side, g_base, strict=True)),
        current_reel_frames_equal_to_ps5g_baseline_reel_v2=sum(a == b for a, b in zip(cur_reel, g_reel, strict=True)),
        current_actions_sha256=load(OUT / 'current/match/match.json')['actions_sha256'],
        ps5g_baseline_actions_sha256=load(OLD / 'baseline/match.json')['actions_sha256'],
        merged_actions_sha256=load(OUT / 'proposed/match/match.json')['actions_sha256'],
        ps5g_final_actions_sha256=load(OLD / 'final/match.json')['actions_sha256'])
    names = ('match_seed20261213.mp4', 'walk_reel.mp4', 'walk_reel_quarter.mp4')
    clips = {n: dict(ps5_final=file_sha(OUT / 'clips' / n), ps5g=file_sha(OLD / 'clips' / n)) for n in names}
    save('clips_and_checks.json', dict(clips=clips, build_checks=checks))
    print(json.dumps(dict(clips=clips, build_checks=checks), indent=1))
    for name in new_m['w2']:
        print(name, 'W1', old_m['w1'][name]['violations'], '->', new_m['w1'][name]['violations'], 'of', new_m['w1'][name]['checks'])
        a, b = old_m['w2'][name], new_m['w2'][name]
        print(name, 'W2 drift', a['max_drift_px'], '->', b['max_drift_px'], 'contacts', a['contacts'], '->', b['contacts'],
              'share', round(a['planted_share'], 4), '->', round(b['planted_share'], 4), 'travel', round(a['travel_px'], 1), '->', round(b['travel_px'], 1),
              'unplanted', b['unplanted_by_state'])
        print(name, 'W5', old_m['w5'][name], '->', new_m['w5'][name])
    for c, s in summary.items():
        print(c, 'W4', s['ps5g'], '->', s['merged'])


if __name__ == '__main__':
    main()
