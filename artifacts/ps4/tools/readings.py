"""PS4 starts, per-tick support, stock changes and damage windows."""
from collections import Counter
import json
import sys

from common import BASE, ROSTER, SEEDS, TICKS, canonical, digest, folder, load, save

PLATFORMS = (('main', 240, 550, 800), ('left', 300, 420, 180),
             ('right', 780, 420, 180), ('top', 500, 290, 280))
RULES = ('probe', 'hurtbox')
MISSES = ('edge', 'height')


# Prior art — SFF PS4 lead f3_probe (2026) and GameLoop AABB test (2026).
# PS4 records both spans, every disagreement and the first miss per rule.
def support(fighter):
    if not fighter['grounded']:
        return ('air', 'air')
    x, y = fighter['position']['x'], fighter['position']['y']
    level = [(name, px, px + width) for name, px, py, width in PLATFORMS if abs(y - (py - 40)) < 1.]
    if not level:
        return ('height', 'height')

    def at(left, right):
        return next((name for name, lo, hi in level if right >= lo and left <= hi), 'edge')

    box = fighter['hurtbox']
    left = x + box['offset']['x']
    return at(x - 22.5, x + 22.5), at(left, left + box['width'])


def read_rows(path, expected=None):
    raw = path.read_bytes()
    if expected is not None:
        assert digest(raw) == expected
    lines = raw.splitlines()
    assert len(lines) == TICKS
    rows = []
    for tick, line in enumerate(lines, 1):
        row = json.loads(line)
        assert row['tick'] == tick and len(row['fighters']) == 2
        for i, f in enumerate(row['fighters']):
            assert f['player_id'] == i and f['stats']['name'] == ROSTER[i]
            assert f['hurtbox']['width'] == (45, 50)[i]
            assert f['hurtbox']['offset']['x'] == (-22.5, -25)[i]
        rows.append(row)
    return rows


def starts(out, runs):
    data = (out / 'starts.jsonl').read_bytes()
    assert digest(data) == runs['starts_sha256']
    states = [json.loads(line) for line in data.splitlines()]
    readings = []
    for seed, r in zip(SEEDS, states, strict=True):
        assert r['tick'] == r['frame'] == 0 and len(r['fighters']) == 2
        for f in r['fighters']:
            x, y = f['position']['x'], f['position']['y']
            ok = f['grounded'] and y == 550 - 40 and 240 <= x <= 1040
            readings.append(dict(seed=seed, player=f['player_id'], x=x, y=y, grounded=f['grounded'], passed=ok))
    count = sum(r['passed'] for r in readings)
    save(out / 'f2_starts.json', dict(passed=count, total=len(readings), starts=readings))
    print('F2', 'PASS' if count == 42 else 'RED', count, 'of', len(readings), 'heights', dict(Counter(r['y'] for r in readings)))
    if out == BASE:
        assert count == 0 and all(r['y'] == 500 and r['grounded'] for r in readings)
    return states


def f3(rows, dest=None):
    counts = {rule: [Counter(), Counter()] for rule in RULES}
    last_edge = {rule: [-1, -1] for rule in RULES}
    first = dict.fromkeys(RULES)
    differences = []
    for row in rows:
        tick = row['tick']
        values = []
        for i, f in enumerate(row['fighters']):
            reading = support(f)
            values.append(dict(zip(RULES, reading)))
            if reading[0] != reading[1]:
                differences.append(dict(tick=tick, player=i, position=f['position'], state=f['state'],
                                        left=f['position']['x'] + f['hurtbox']['offset']['x'],
                                        right=f['position']['x'] + f['hurtbox']['offset']['x'] + f['hurtbox']['width'],
                                        **values[-1]))
            for rule, kind in zip(RULES, reading):
                player = counts[rule][i]
                player[kind] += 1
                if kind == 'edge':
                    player['episodes'] += int(tick != last_edge[rule][i] + 1)
                    last_edge[rule][i] = tick
                if kind in MISSES and first[rule] is None:
                    first[rule] = tick
        if dest is not None:
            dest.write(canonical(dict(tick=tick, fighters=values)) + b'\n')
    report = dict(differences=differences, fighter_ticks=2 * len(rows))
    for rule, pair in counts.items():
        fighters = []
        for player in pair:
            assert sum(player[k] for k in ('air', *MISSES, *(p[0] for p in PLATFORMS))) == len(rows)
            fighters.append(dict(edge=player['edge'], height=player['height'], episodes=player['episodes'],
                                 air=player['air'], standing={p[0]: player[p[0]] for p in PLATFORMS}))
        report[rule] = dict(fighters=fighters, first=first[rule], misses=sum(p['edge'] + p['height'] for p in pair))
    return report


# Prior art — SFF PS4 F5 (2026), GameLoop knockout order and damage_percent.
# PS4 records positive transitions and the latest such tick before each loss.
def losses(rows, initial, restarts):
    before = initial
    hits = [[], []]
    last = [None, None]
    events = []
    seen = []
    match_start = 1
    for row in rows:
        tick = row['tick']
        if before['over']:
            before = initial
            last = [None, None]
            match_start = tick
            seen.append(tick - 1)
        for i, (old, new) in enumerate(zip(before['fighters'], row['fighters'], strict=True)):
            lost = old['stocks'] - new['stocks']
            assert lost in (0, 1)
            if lost:
                assert new['damage_percent'] == 0
                low = max(match_start, tick - 180)
                events.append(dict(tick=tick, player=i, stocks_before=old['stocks'], stocks_after=new['stocks'],
                                   damage_before=old['damage_percent'], last_damage_tick=last[i],
                                   first_tick_in_window=low, last_tick_in_window=tick - 1,
                                   walkoff=last[i] is None or last[i] < low))
            elif new['damage_percent'] > old['damage_percent']:
                hits[i].append(tick)
                last[i] = tick
            else:
                assert new['damage_percent'] == old['damage_percent']
        before = row
    assert seen == restarts
    return dict(losses=len(events), walkoffs=sum(e['walkoff'] for e in events), events=events,
                damage_ticks=hits, rematches_after=restarts)


def measure(out):
    runs = load(out / 'runs.json')
    initial = starts(out, runs)
    records, stocks = [], []
    (out / 'support').mkdir()
    for seed, meta, start in zip(SEEDS, runs['runs'], initial, strict=True):
        assert seed == meta['seed'] and meta['ticks'] == TICKS
        rows = read_rows(out / 'traces' / f'{seed}.jsonl', meta['file_sha256'])
        with (out / 'support' / f'{seed}.jsonl').open('xb') as dest:
            support_row = dict(seed=seed, **f3(rows, dest))
        stock = dict(seed=seed, **losses(rows, start, meta['rematches_after']))
        stocks.append(stock)
        records.append(support_row)
        print(seed, *(f"{r} misses {support_row[r]['misses']} first {support_row[r]['first']}" for r in RULES),
              'walkoffs', stock['walkoffs'], 'of', stock['losses'])
    ticks = sum(r['fighter_ticks'] for r in records)
    assert ticks == 151200
    totals = {}
    for rule in RULES:
        misses = sum(r[rule]['misses'] for r in records)
        p = [p for r in records for p in r[rule]['fighters']]
        totals[rule] = dict(misses=misses, **{k: sum(x[k] for x in p) for k in (*MISSES, 'episodes', 'air')})
        print('F3', rule, 'PASS' if misses == 0 else 'RED', misses, 'of', ticks, totals[rule])
    save(out / 'f3_support.json', dict(fighter_ticks=ticks, totals=totals, seeds=records))
    walkoffs = sum(r['walkoffs'] for r in stocks)
    total = sum(r['losses'] for r in stocks)
    save(out / 'f5_walkoffs.json', dict(ticks_before=180, walkoffs=walkoffs, losses=total, seeds=stocks))
    print('F5 walkoffs', walkoffs, 'of', total)
    if out == BASE:
        first = records[0]['probe']['fighters']
        assert [(p['edge'], p['height'], p['episodes']) for p in first] == [(830, 539, 15), (326, 70, 5)]
        assert totals['probe']['misses'] > 0 and totals['hurtbox']['misses'] > 0
    elif not runs['runs'][0]['forced_start']:
        if load(out / 'f2_starts.json')['passed'] != 42 or any(t['misses'] for t in totals.values()):
            sys.exit(1)


if __name__ == '__main__':
    measure(folder(sys.argv[1]))
