import json, sys
P = [(240, 550, 800), (300, 420, 180), (780, 420, 180), (500, 290, 280)]
FO = 40
rows = [json.loads(l) for l in open(sys.argv[1])]
for i in 0, 1:
    off, lev = [], []
    for t, r in enumerate(rows):
        f = r['fighters'][i]
        if not f['grounded']:
            continue
        x, y = f['position']['x'], f['position']['y']
        lo = x + f['hurtbox']['offset']['x']
        hi = lo + f['hurtbox']['width']
        level = [(px, py, w) for px, py, w in P if abs(y - (py - FO)) < 1.0]
        if not level:
            lev.append(t)
        elif not any(hi >= px and lo <= px + w for px, py, w in level):
            off.append(t)
    eps = sum(1 for k, t in enumerate(off) if k == 0 or off[k - 1] != t - 1)
    print(f'fighter {i}: grounded past an edge {len(off)} ticks in {eps} episodes; grounded off standing height {len(lev)} ticks' + (f' (ticks {lev[0]}-{lev[-1]})' if lev else ''))
print('ticks', len(rows))
