"""PS5_G_A2: W4 per-kind counts and failing events from a reel reading, against PS5_I's w4_events.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'artifacts/ps5_ga2'
PS5I = ROOT / 'artifacts/ps5_final/w4_events.json'
KINDS = ('start', 'stop', 'turn')


def count(events, kind):
    return dict(passed=sum(e['passed'] for e in events if e['kind'] == kind), total=sum(e['kind'] == kind for e in events))


def main(reading, name):
    new = json.loads((OUT / reading).read_text())['w4']
    old = json.loads(PS5I.read_text())
    totals = {k: dict(passed=0, total=0) for k in KINDS}
    per = {}
    for c, events in new.items():
        per[c] = dict(counts={k: count(events, k) for k in KINDS}, failed=[e for e in events if not e['passed']],
                      stops=[e for e in events if e['kind'] == 'stop'],
                      ps5i_stops=[e for e in old['merged'][c] if e['kind'] == 'stop'])
        for k in KINDS:
            for f in ('passed', 'total'):
                totals[k][f] += per[c]['counts'][k][f]
    record = dict(rule='PS5_G W4 (reelkit.events, copied unchanged): stops plant within 12 frames', source=reading,
                  ps5i_source='artifacts/ps5_final/w4_events.json', totals=totals, per_character=per)
    with (OUT / name).open('x') as f:
        json.dump(record, f, allow_nan=False, indent=2)
        f.write('\n')
    print('W4', {k: f"{v['passed']}/{v['total']}" for k, v in totals.items()})
    for c, p in per.items():
        print(c, [(e['label'], e['tick'], e['plant_offset'], e['passed']) for e in p['stops']])
        print(c, 'PS5_I', [(e['label'], e['tick'], e['plant_offset'], e['passed']) for e in p['ps5i_stops']])


if __name__ == '__main__':
    main(*sys.argv[1:3])
