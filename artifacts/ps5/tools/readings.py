"""PS5 travel, walk-offs and match results."""
from collections import Counter
from hashlib import sha256
import json
import sys

from common import BASE, PS5, ROSTER, SEEDS, TICKS, canonical, digest, folder, load, save

ATTACKS = ('ATTACKING', 'SPECIAL', 'COUNTER', 'REFLECTING')


# Prior art — SFF PS4 readings and PS3 motion (2026), PS5 adds distances by resulting state.
def rows(out):
    meta = load(out / 'runs.json')
    initial = (out / 'starts.jsonl').read_bytes()
    assert digest(initial) == meta['starts_sha256']
    for seed, info, raw in zip(SEEDS, meta['runs'], initial.splitlines(), strict=True):
        assert seed == info['seed'] and info['ticks'] == TICKS and info['fighters'] == list(ROSTER)
        assert info['stage'] == 'Battlefield' and not info['forced_start']
        start = json.loads(raw)
        assert start['tick'] == start['frame'] == 0 and all(f['stocks'] == 3 for f in start['fighters'])
        data = (out / 'traces' / f'{seed}.jsonl').read_bytes()
        assert digest(data) == info['file_sha256']
        history = []
        seq = sha256()
        seen = Counter()
        for tick, line in enumerate(data.splitlines(), 1):
            state = json.loads(line)
            assert state['tick'] == tick and len(state['fighters']) == 2
            for i, f in enumerate(state['fighters']):
                assert f['player_id'] == i and f['stats']['name'] == ROSTER[i]
                seen[f['state'].split('.')[1]] += 1
            seq.update(sha256(line).digest())
            history.append(state)
        assert len(history) == TICKS and seq.hexdigest() == info['trace_sha256'] and seen == info['states']
        yield info, start, history


class Travel:
    def __init__(self):
        self.distance = Counter()
        self.attacks = Counter()
        self.samples = Counter()

    def add(self, previous, current):
        dx = abs(current['position']['x'] - previous['position']['x'])
        state = current['state'].split('.')[1]
        self.samples[state] += 1
        self.distance[state] += dx
        if state in ATTACKS:
            self.attacks[current['current_attack']['attack_type'].split('.')[1]] += dx

    def combine(self, player):
        self.distance.update(player.distance)
        self.attacks.update(player.attacks)
        self.samples.update(player.samples)

    def report(self):
        total = sum(self.distance.values())
        attack = sum(self.distance[k] for k in ATTACKS)
        stride = self.distance['WALKING'] + self.distance['RUNNING']
        assert abs(attack - sum(self.attacks.values())) < 1e-6
        return dict(distance_px=total, by_state_px=self.distance, by_attack_px=self.attacks,
                    samples=self.samples, attack_px=attack, walk_run_px=stride,
                    attack_share=attack / total if total else None, walk_run_share=stride / total if total else None)


def travel(history, initial, include_landing):
    players = [Travel(), Travel()]
    before = initial
    for state in history:
        if before['over']:
            before = initial
        for i, (old, new) in enumerate(zip(before['fighters'], state['fighters'], strict=True)):
            if new['grounded'] and (old['grounded'] or include_landing) and old['stocks'] == new['stocks']:
                players[i].add(old, new)
        before = state
    return players


def pooled(players):
    total = Travel()
    for player in players:
        total.combine(player)
    return dict(total.report(), players={name: p.report() for name, p in zip(ROSTER, players, strict=True)})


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


# Prior art — SFF PS4 F5 (2026) and SFF GameState.check_match_over (2026).
# PS5 records both completed and interrupted bouts with per-player stock accounting.
def scores(history, stock):
    bouts = []
    before = 0
    for state in history:
        if state['over'] or state['tick'] == TICKS:
            bouts.append(dict(first=before + 1, last=state['tick'], over=state['over'],
                              winner=state['winner'], stocks=[f['stocks'] for f in state['fighters']]))
            before = state['tick']
    result = {}
    for i, name in enumerate(ROSTER):
        events = [e for e in stock['events'] if e['player'] == i]
        assert sum(3 - b['stocks'][i] for b in bouts) == len(events)
        result[name] = dict(wins=sum(b['over'] and b['winner'] == i for b in bouts),
                            stocks_left=sum(b['stocks'][i] for b in bouts), losses=len(events),
                            stocks_taken=stock['losses'] - len(events), walkoffs=sum(e['walkoff'] for e in events))
    return dict(players=result, completed=sum(b['over'] for b in bouts), unfinished=int(not history[-1]['over']),
                ties=sum(b['over'] and b['winner'] is None for b in bouts), bouts=bouts)


def measure(out):
    players = [[Travel(), Travel()], [Travel(), Travel()]]
    distances, records, results = [], [], []
    for info, start, history in rows(out):
        seed = info['seed']
        stock = dict(seed=seed, **losses(history, start, info['rematches_after']))
        result = scores(history, stock)
        records.append(stock)
        results.append(dict(seed=seed, **result))
        values = []
        for landing in (False, True):
            paired = travel(history, start, landing)
            values.append(pooled(paired))
            for i, p in enumerate(paired):
                players[landing][i].combine(p)
        distances.append(dict(seed=seed, **values[0], with_landing=values[1]))
        print(seed, 'attack', values[0]['attack_share'], 'walk/run', values[0]['walk_run_share'],
              'walkoffs', stock['walkoffs'], '/', stock['losses'])
    main = pooled(players[0])
    assert main['distance_px'] > 0
    travel_summary = dict(**main, with_landing=pooled(players[1]), seeds=distances,
                          rule='sum abs(delta x), both ticks grounded, post-step state, no stock/reset jumps')
    save(out / 'travel_by_state.json', travel_summary)
    totals = {name: {key: sum(r['players'][name][key] for r in results)
                     for key in results[0]['players'][name]} for name in ROSTER}
    score = {key: sum(r[key] for r in results) for key in ('completed', 'unfinished', 'ties')}
    assert score['completed'] == sum(p['wins'] for p in totals.values()) + score['ties']
    save(out / 'scores.json', dict(**score, players=totals, seeds=results))
    counts = dict(ticks_before=180, walkoffs=sum(r['walkoffs'] for r in records),
                  losses=sum(r['losses'] for r in records), seeds=records)
    save(out / 'walkoffs.json', counts)
    print('Totals', main['distance_px'], 'attack', main['attack_share'], 'walk/run', main['walk_run_share'])
    print('Walkoffs', counts['walkoffs'], 'of', counts['losses'], totals)
    if out == BASE:
        prior = PS5.parent / 'ps4/final'
        old = load(prior / 'runs.json')
        current = load(out / 'runs.json')
        print('PS4 runs reproduced', sum(a == b for a, b in zip(old['runs'], current['runs'], strict=True)))
        print('PS4 F5 reproduced', counts == load(prior / 'f5_walkoffs.json'))
        print('GLIDE calibration', 'PASS' if main['attack_share'] > .5 else 'RED')
        if main['attack_share'] <= .5:
            sys.exit(1)


if __name__ == '__main__':
    measure(folder(sys.argv[1]))
