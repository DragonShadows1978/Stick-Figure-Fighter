"""PS5_G_A2 G1: W1, W2, W4, W5 on the seeded match and the reel, PS5_I's merged reading -> this branch."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'artifacts/ps5_ga2'
OLD = ROOT / 'artifacts/ps5_final'


def load(p):
    return json.loads(Path(p).read_text())


def main():
    om, nm = load(OLD / 'proposed/match/readings.json'), load(OUT / 'proposed/match/readings.json')
    orl, nrl = load(OLD / 'proposed/reel/reel_readings.json'), load(OUT / 'proposed/reel/reel_readings.json')
    oa, na = (load(p / 'proposed/match/match.json')['actions_sha256'] for p in (OLD, OUT))
    lines, rows = [], {}
    for name in nm['w1']:
        a, b = om['w1'][name], nm['w1'][name]
        lines.append(f"W1 {name}: violations {a['violations']} -> {b['violations']} of {b['checks']}")
        a, b = om['w2'][name], nm['w2'][name]
        lines.append(f"W2 {name}: max drift {a['max_drift_px']} -> {b['max_drift_px']} px, over 1px {a['over_1px']} -> {b['over_1px']}, "
                     f"contacts {a['contacts']} -> {b['contacts']}, planted share {a['planted_share']:.5f} -> {b['planted_share']:.5f}")
        a, b = om['w5'][name], nm['w5'][name]
        lines.append(f"W5 {name}: over 0.01 {a['over']} -> {b['over']} of {b['checked']}, max err {a['max_err']:.3g} -> {b['max_err']:.3g}")
        rows[name] = dict(w1=[om['w1'][name]['violations'], b and nm['w1'][name]['violations']],
                          w2=dict(ps5i={k: om['w2'][name][k] for k in ('contacts', 'max_drift_px', 'over_1px', 'planted_share')},
                                  now={k: nm['w2'][name][k] for k in ('contacts', 'max_drift_px', 'over_1px', 'planted_share')}),
                          w5=dict(ps5i={k: om['w5'][name][k] for k in ('checked', 'max_err', 'over')},
                                  now={k: nm['w5'][name][k] for k in ('checked', 'max_err', 'over')}))
    for kind in ('start', 'stop', 'turn'):
        a = sum(e['passed'] for c in orl['w4'] for e in orl['w4'][c] if e['kind'] == kind)
        b = sum(e['passed'] for c in nrl['w4'] for e in nrl['w4'][c] if e['kind'] == kind)
        n = sum(e['kind'] == kind for c in nrl['w4'] for e in nrl['w4'][c])
        lines.append(f"W4 reel {kind}s: {a}/{n} -> {b}/{n}")
    for c in nrl['w1_reel']:
        a, b = orl['w1_reel'][c], nrl['w1_reel'][c]
        x, y = orl['w2_reel'][c], nrl['w2_reel'][c]
        lines.append(f"reel {c}: W1 {a['violations']} -> {b['violations']}; W2 drift {x['max_drift_px']} -> {y['max_drift_px']}, "
                     f"share {x['planted_share']} -> {y['planted_share']}")
    lines.append(f"match actions_sha256 equal to PS5_I: {oa == na} ({na})")
    with (OUT / 'g1.json').open('x') as f:
        json.dump(dict(lines=lines, match=rows, ps5i_sources=['artifacts/ps5_final/proposed/match/readings.json',
                                                             'artifacts/ps5_final/proposed/reel/reel_readings.json']),
                  f, indent=2, allow_nan=False)
        f.write('\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
