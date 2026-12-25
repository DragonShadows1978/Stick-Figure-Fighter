"""PS5_PT_A1 frozen training and evaluation receipts."""
from collections import Counter
import csv
from datetime import datetime
import json
from math import isclose
from pathlib import Path

from common import (CHARACTERS, DEFAULT, FINAL, PS5, RETRAINED, ROOT, ROSTER, SEEDS, SHIPPED,
                    TICKS, digest, folder, hashes, load, save, weight, weights)

A1 = PS5 / 'a1'
LOG = PS5 / 't1_training/a1'
MIXED = A1 / 'h2h_rush_new'
PARTIAL = A1 / 'retrained_partial'
REASON = 'Training timeout (rc=124), no retrained ZONE checkpoint.'


def timestamp(path):
    return datetime.fromisoformat(path.read_text().strip())


# Prior art — SFF trainer.PPOTrainer and PS5_PT receipts (2026), NIST FIPS 180-4 (2015).
# A1 reconciles completed updates with each ten-game interval. Unverified — lead to check "FIPS 180-4".
def training():
    start = load(LOG / 'train_start.json')
    probe = load(LOG / 'probe.json')
    begin, end = (timestamp(LOG / ('train.' + p)) for p in ('begin', 'end'))
    assert timestamp(A1/'shipped/end_utc') < timestamp(LOG/'probe.begin') < timestamp(LOG/'probe.end') < begin
    assert end < timestamp(PARTIAL/'start_utc')
    assert (LOG / 'train.exit').read_text().strip() == 'rc=124'
    assert 'timeout 10800s ' + start['command'] in (LOG / 'train.command').read_text()
    assert probe['inputs'] == start['inputs'] == hashes(map(Path, start['inputs']))
    assert start['config'] == probe['config'] and start['config']['games_per_iteration'] == 10
    assert start['device'] == 'cpu' and start['omp_num_threads'] == start['torch_threads'] == 4
    assert start['opponent'] == 'evaluate.RandomPolicy' and start['opponent_character'] == 'FLEX'
    assert start['seeds'] == dict(zip(CHARACTERS, range(2026121401, 2026121405), strict=True))
    records = [json.loads(line) for line in (LOG/'train.jsonl').read_bytes().splitlines()]
    console = (LOG / 'train.log').read_text().splitlines()
    assert json.loads(console[0]) == start
    arms = {}
    logged = []
    for name, seed in start['seeds'].items():
        group = [r for r in records if r['character'] == name]
        logged.extend(group)
        games, updates = [], []
        previous = 0
        for r in group:
            assert r['seed'] == seed and r['torch_threads'] == 4
            assert 0 < r['seconds'] <= r['stream_seconds'] and previous < r['stream_seconds']
            previous = r['stream_seconds']
            if r['event'] == 'game':
                assert len(games) // 10 == len(updates)
                assert 0 < r['frames'] <= 10800 and r['won'] == (r['winner'] == 0)
                games.append(r)
            else:
                assert r['event'] == 'update' and r['update'] == len(updates) + 1
                assert r['update'] * 10 == len(games)
                assert r['transitions'] == sum(g['frames'] for g in games[-10:])
                updates.append(r)
                summary = f"{name} game {len(games)} update {len(updates)} steps {sum(g['frames'] for g in games)} elapsed {previous}"
                assert summary in console
            assert r['game'] == len(games)
        path = weight(name, False)
        receipt = LOG / (name.lower() + '.json')
        frames = sum(g['frames'] for g in games)
        applied = sum(u['transitions'] for u in updates)
        wins = sum(g['won'] for g in games)
        stored = None
        if len(updates) == 40:
            stored = load(receipt)
            assert stored['frames'] == frames and stored['wins'] == wins and stored['games'] == len(games) == 400
            assert stored['seed'] == seed and stored['updates'] == 40 and stored['tensors_checked'] == 8
            assert stored['sha256'] == digest(path.read_bytes()) and stored['path'] == str(path)
            assert stored['batch_wall_seconds'] == previous and json.dumps(stored) in console
        else:
            assert not path.exists() and not receipt.exists()
        arms[name] = dict(seed=seed if group else None, games=len(games), updates=len(updates), frames=frames,
                          training_wins=wins, updated_frames=applied, last_stream_seconds=previous if group else None,
                          collection_seconds=sum(g['seconds'] for g in games), update_seconds=sum(u['seconds'] for u in updates),
                          checkpoint=stored)
    assert logged == records
    paths = [weight(n, False) for n, a in arms.items() if a['checkpoint']]
    assert sorted(RETRAINED.iterdir()) == paths
    totals = {k: sum(a[k] for a in arms.values()) for k in ('games','updates','frames','updated_frames')}
    print('T1 RED', totals, 'outputs', hashes(paths))
    return dict(status='RED', stop='PS5_PT rule 5, training time limit', exit_code=124, timeout_seconds=10800,
                start_utc=begin.isoformat(), end_utc=end.isoformat(), shell_interval_seconds=(end-begin).total_seconds(),
                complete_run_seconds=None, planned_games=1600, planned_updates=160, **totals,
                policies_sha256=hashes(paths), metadata=start, probe=probe['result'], characters=arms)


# Prior art — SFF evaluate_vs_random, PS5_PT (2026) paired seeds, David's PS5 ruling (2026).
# A1 reports absent candidates separately from measured misses.
def compare():
    old = load(PS5 / 't2_shipped_fixed.json')
    new = load(PARTIAL / 't2_vs_random.json')
    assert old == load(A1 / 'shipped/t2_vs_random.json')
    assert old['sources'] == hashes(map(Path, old['sources']))
    assert old['shipped'] and not new['shipped']
    assert all(new[k] == v for k, v in old.items() if k not in ('results', 'shipped'))
    assert old['frame_cap'] == 10800 and old['stage'] == 'battlefield' and old['stocks'] == 3
    assert old['opponent'] == 'evaluate.RandomPolicy' and old['torch_threads'] == 4 and old['mirror']
    assert tuple(old['results']) == CHARACTERS[:3] and tuple(new['results']) == CHARACTERS[:2]
    for arm, directory in ((old, A1/'shipped'), (new, PARTIAL)):
        for n, result in arm['results'].items():
            assert result == load(directory / f't2_{n.lower()}.json')
            path = weight(n, arm['shipped'])
            assert result['path'] == str(path) and result['sha256'] == digest(path.read_bytes())
            counts = Counter()
            for seed, game in zip(range(1, 101), result['games'], strict=True):
                side = (seed - 1) % 2
                winner = game['winner']
                assert game['seed'] == seed and game['policy_player'] == side
                assert 0 < game['frames'] <= 10800 and game['won'] == (winner == side)
                if winner is None:
                    assert game['frames'] == 10800
                    counts['unresolved'] += 1
                else:
                    assert winner in (0, 1) and game['final_stocks'][1-winner] == 0
                    counts['wins' if winner == side else 'losses'] += 1
                counts['frames'] += game['frames']
            assert all(result[k] == counts[k] for k in ('wins','losses','unresolved','frames'))
            assert result['win_rate'] == counts['wins'] / 100
    comparison = {}
    for n in CHARACTERS:
        a = old['results'].get(n)
        b = new['results'].get(n)
        delta = b['wins'] - a['wins'] if a and b else None
        comparison[n] = dict(bar=a and a['wins'], retrained_wins=b and b['wins'], delta=delta,
                             meets_bar=None if delta is None else delta >= 0)
    eligible = all(comparison[n]['meets_bar'] is True for n in CHARACTERS[:3])
    print('T2', comparison, 'eligible', eligible)
    return dict(status='PARTIAL', shipping_eligible=eligible, comparison=comparison, fixed_shipped=old,
                fixed_retrained_partial=new, no_bar=['GRAB'], missing=['ZONE','GRAB'])


# Prior art — PS4 F5, PS5_PT verify_stop and readings (2026).
# A1 checks explicit damage slices and distances against the two recorded fixed-game arms.
def recount(out, paths):
    meta = load(out/'runs.json')
    travel = load(out/'travel_by_state.json')
    f5 = load(out/'walkoffs.json')
    scores = load(out/'scores.json')
    assert meta['sources'] == hashes([Path('game_engine.py'), Path('characters.py')])
    assert meta['policies'] == hashes(paths) and f5['ticks_before'] == 180
    starts = (out / 'starts.jsonl').read_bytes()
    assert meta['starts_sha256'] == digest(starts)
    events, windows = [], []
    distances, stride = [0.,0.], [0.,0.]
    for seed, run, opening, losses, score in zip(SEEDS, meta['runs'], starts.splitlines(), f5['seeds'], scores['seeds'], strict=True):
        assert seed == run['seed'] == losses['seed'] == score['seed']
        assert run['weights'] == list(map(str, paths)) and run['stage'] == 'Battlefield'
        assert not run['forced_start'] and run['rematches_after'] == [] and run['ticks'] == TICKS
        raw = (out / 'traces' / f'{seed}.jsonl').read_bytes()
        assert digest(raw) == run['file_sha256']
        previous = json.loads(opening)['fighters']
        assert [f['stocks'] for f in previous] == [3,3]
        damage = [[],[]]
        found = []
        for tick, line in zip(range(1,TICKS+1), raw.splitlines(), strict=True):
            row = json.loads(line)
            assert row['tick'] == tick and not row['over'] and row['winner'] is None
            for i, (p, q) in enumerate(zip(previous, row['fighters'], strict=True)):
                assert q['stats']['name'] == ROSTER[i] and q['player_id'] == i
                if q['stocks'] != p['stocks']:
                    assert p['stocks'] == q['stocks'] + 1
                    found.append((tick,i,not any(damage[i][-180:])))
                elif p['grounded'] and q['grounded']:
                    dx = abs(q['position']['x'] - p['position']['x'])
                    distances[i] += dx
                    if q['state'].split('.')[-1] in ('WALKING','RUNNING'):
                        stride[i] += dx
                damage[i].append(q['damage_percent'] > p['damage_percent'])
            previous = row['fighters']
        assert found == [(e['tick'],e['player'],e['walkoff']) for e in losses['events']]
        events.extend(dict(seed=seed, tick=t, fighter=ROSTER[i], walkoff=w) for t,i,w in found)
        left = [f['stocks'] for f in previous]
        assert score['bouts'] == [dict(first=1, last=TICKS, over=False, winner=None, stocks=left)]
        lost = {name: 3-left[i] for i,name in enumerate(ROSTER)}
        for i, name in enumerate(ROSTER):
            p = score['players'][name]
            assert lost[name] == p['losses'] == sum(player==i for _,player,_ in found)
            assert p['stocks_taken'] == 3-left[1-i] and p['stocks_left'] == left[i]
            assert p['walkoffs'] == sum(player==i and w for _,player,w in found) and p['wins'] == 0
        windows.append(dict(seed=seed, stocks_lost=lost, total=sum(lost.values())))
    assert len(events) == f5['losses'] and sum(e['walkoff'] for e in events) == f5['walkoffs']
    for i, name in enumerate(ROSTER):
        for field, total in scores['players'][name].items():
            assert total == sum(r['players'][name][field] for r in scores['seeds'])
        assert isclose(distances[i], travel['players'][name]['distance_px'], rel_tol=1e-10)
        assert isclose(stride[i], travel['players'][name]['walk_run_px'], rel_tol=1e-10)
    assert isclose(sum(stride)/sum(distances), travel['walk_run_share'], rel_tol=1e-10)
    assert scores['completed'] == scores['ties'] == 0 and scores['unfinished'] == 21
    print(out.relative_to(PS5), 'rows', len(windows)*TICKS, scores['players'], 'walk/run', travel['walk_run_share'])
    return dict(policies=meta['policies'], rows=len(windows)*TICKS, observations=len(windows)*TICKS*2,
                events=events, losses=f5['losses'], walkoffs=f5['walkoffs'], per_match=windows, scores=scores,
                travel={k:v for k,v in travel.items() if k!='seeds'})


def report():
    assert folder(A1) == A1 and Path.cwd() == ROOT
    t1, t2 = training(), compare()
    fixed = recount(FINAL, weights(True))
    mixed = recount(MIXED, (weight('RUSH', False), weight('ZONE', True)))
    audit = load(FINAL/'stock_audit.json')['fixed']
    assert audit['losses'] == fixed['losses'] == audit['walkoffs'] == fixed['walkoffs'] == 0
    assert audit['observations'] == fixed['observations']
    assert not t2['shipping_eligible'] and DEFAULT == SHIPPED and weights() == weights(True)
    for d in (A1/'default', A1/'shipped_flag'):
        assert load(d/'runs.json') == load(FINAL/'runs.json')
        assert (d/'starts.jsonl').read_bytes() == (FINAL/'starts.jsonl').read_bytes()
        for run in load(d/'runs.json')['runs']:
            assert digest((d/'traces'/f"{run['seed']}.jsonl").read_bytes()) == run['file_sha256']
    save(LOG/'status.json', t1)
    save(A1/'t2_vs_random.json', t2)
    save(A1/'t3_walkoffs.json', dict(status='NOT MEASURED', reason=REASON, bar=0, ticks_before=180,
         fixed_shipped=load(FINAL/'walkoffs.json'), players=fixed['scores']['players'], fixed_retrained=None))
    save(A1/'t4_report.json', dict(status='PARTIAL', reason=REASON, fixed_shipped=fixed, fixed_retrained=None,
         head_to_head=dict(retrained_rush_shipped_zone=mixed, shipped_rush_retrained_zone=None)))
    save(A1/'default.json', dict(status='PASS', default=str(DEFAULT), shipping_eligible=False,
         reasons=t2['comparison'], flags=['(none)','--shipped'], matched_seeds_per_flag=len(SEEDS),
         matched_rows_per_flag=len(SEEDS)*TICKS, policies=fixed['policies']))
    with (A1/'t4_stocks_lost.csv').open('x', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(['seed'] + [f'{arm}_{n}' for arm in ('shipped','retrained','new_rush_old_zone','old_rush_new_zone')
                                    for n in (*ROSTER,'total')])
        for control, candidate in zip(fixed['per_match'], mixed['per_match'], strict=True):
            assert control['seed'] == candidate['seed']
            row = [control['seed']]
            for window in (control, None, candidate, None):
                row.extend([*window['stocks_lost'].values(), window['total']] if window else ['NA']*3)
            writer.writerow(row)


if __name__ == '__main__':
    report()
