"""Cross-check the PS3 evidence against raw records and current sources."""
import ast
from collections import Counter
import io
import json
import math
from pathlib import Path
import sys
import tokenize

import numpy as np

from stagekit import BASE, PS3, ROOT, SEED, SIZE, TICKS, digest, load, save, setup

F = PS3/'final'
ARMS = (BASE, F)


# Prior art — PSF (2023) Python AST and tokenizer, PS1 lean.py (2026), NIST SHA-256 (2015).
# PS3 keeps source citations in place. Unverified — lead to check "Python ast dump tokenize", "FIPS 180-4".
def sources():
    def read(folder):
        files = {}
        for row in (folder/'sources.sha256').read_text().splitlines():
            value,name = row.split('  ',1)
            files[name]=value
        return files

    b, f = map(read,ARMS)
    assert b.keys() <= f.keys()
    changes = sorted(name for name in b if b[name]!=f[name])
    additions = sorted(f.keys()-b.keys())
    assert changes==['art_surface.py','main.py','renderer.py']
    assert additions==['fighter_animation.py','fighter_art.py','tests/test_ps3.py']
    for name,value in f.items():
        assert digest(Path(name).read_bytes())==value
    lean = {}
    for name in changes+additions:
        s = Path(name).read_text()
        lines = s.splitlines(keepends=True)
        comments = 0
        for t in tokenize.generate_tokens(io.StringIO(s).readline):
            if t.type == tokenize.COMMENT:
                lines[t.start[0]-1]=lines[t.start[0]-1][:t.start[1]]+'\n'
                comments+=1
        tree = ast.parse(s)
        assert ast.dump(tree)==ast.dump(ast.parse(''.join(lines)))
        docs = [ast.get_docstring(n,clean=False) for n in ast.walk(tree)
                if isinstance(n,(ast.Module,ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef))]
        assert not any('\n' in d for d in docs if d)
        lean[name] = dict(parse_equal=True,comments=comments,one_line_docs=sum(bool(d) for d in docs))
    return dict(baseline=len(b),final=len(f),changed=changes,added=additions,lean=lean)


# Prior art — pytest project (2024) node IDs. PS3 compares both censuses and failure logs.
# Unverified — lead to check "pytest node id".
def tests():
    def cases(arm):
        records = (arm/'collected.log').read_text().splitlines()
        suite = {s for s in records if '::' in s and ' ' not in s}
        evidence = (arm/'tests.log').read_text().splitlines()
        failed = {r.split()[1] for r in evidence if r.startswith('FAILED ')}
        assert len(failed)==sum('RuntimeError: Cannot open display: :99' in r for r in evidence if r.startswith('E '))==9
        assert failed < suite and f'9 failed, {len(suite)-9} passed, 46 warnings' in evidence[-1]
        return suite-failed,failed

    (b,old),(f,new) = map(cases,ARMS)
    assert old==new and b < f and (len(b),len(f))==(71,96)
    assert all(s.startswith('tests/test_ps3.py::') for s in f-b)
    return dict(retained=len(b&f),lost=sorted(b-f),new_passes=sorted(f-b),same_failures=sorted(old))


# Prior art — SFF PS1 (2026), SHA-256 (NIST 2015). PS3 reads the raw rows in order.
# Unverified — lead to check "FIPS 180-4".
def rows(folder,name):
    return [json.loads(s) for s in (folder/f'{name}.jsonl').read_bytes().splitlines()]


def trace():
    archive = load(ROOT/'artifacts/ps1/final/trace.json')
    all_hashes = []
    for path in ARMS:
        seq = [digest(line) for line in (path/'trace.jsonl').read_bytes().splitlines()]
        receipt = load(path/'trace.json')
        assert seq==receipt['per_tick_sha256']==archive['per_tick_sha256'] and len(seq)==TICKS
        whole = digest(b''.join(bytes.fromhex(x) for x in seq))
        assert whole==receipt['trace_sha256']==archive['trace_sha256']
        all_hashes.append(seq)
        data = rows(path,'motion')
        assert len(data)==2*TICKS
        for i,raw in enumerate(rows(path,'trace')):
            for j, f in enumerate(raw['fighters']):
                draw = data[2*i+j]
                assert raw['tick']==i+1==draw['tick'] and raw['frame']==draw['game_frame']
                assert raw['freeze']==draw['freeze'] and f['player_id']==draw['player']==j
                assert f['state'].split('.')[-1]==draw['state']
                assert f['position']==dict(zip(('x','y'),draw['position'],strict=True))
                assert all(f[field]==draw[field] for field in ('attack_frame','state_frame','grounded','facing_right'))
        for record in ('match','trace','pacing'):
            m = load(path/(record+'.json'))
            assert m['actions_sha256']==archive['actions_sha256'] and m['seed']==SEED
    assert all_hashes[0]==all_hashes[1]
    base, final = (load(path/'checkpoints.json') for path in ARMS)
    assert base==final and len(final)==49
    for row in final:
        assert row['ticks']==120 and digest(Path(row['path']).read_bytes())==row['sha256']
    return dict(verified_per_tick=len(all_hashes[0]),trace_sha256=whole,draws_per_arm=len(data),
                actions_sha256=archive['actions_sha256'],checkpoints=len(final),ticks=sum(r['ticks'] for r in final))


# Prior art — Hyndman & Fan (1996) type 7. PS3 reads actual post-copy stamps and replay differences.
# Unverified — lead to check "Hyndman Fan type 7 quantiles".
def pacing(folder):
    p = load(folder/'presents.json')
    result = load(folder/'pacing.json')
    assert p['tick_numbers']==list(range(1,TICKS+2))
    ns = p['timestamps_ns']
    ms = [(v-u)*1.0/1000000 for u,v in zip(ns,ns[1:])]
    assert ms==result['intervals_ms'] and len(ms)==TICKS and min(ms)>0
    assert p['transport']==result['transport'] and p['resolution']==list(SIZE) and p['target_fps']==60
    assert sum(v>33.3 for v in ms)==result['over_33_3_ms']==0
    ordered = sorted(ms)
    for q in (50,99):
        s = (len(ms)-1)*q/100
        lo = int(s)
        qv = ordered[lo]+(ordered[lo+1]-ordered[lo])*(s-lo)
        assert abs(qv-result[f'p{q}_ms']) < 1e-10
    mutation = load(folder/'replay37.json')
    assert mutation['source_sha256']==digest((folder/'pacing.json').read_bytes())
    changed = [i for i,(a,b) in enumerate(zip(ms,mutation['intervals_ms'],strict=True)) if a!=b]
    assert changed==mutation['changed_indices'] and len(changed)==37 and not mutation['passed']
    assert sum(v>33.3 for v in mutation['intervals_ms'])==37
    return dict(intervals=len(ms),transport=p['transport'],replay_changes=len(changed),
                p50=result['p50_ms'],p99=result['p99_ms'],over=result['over_33_3_ms'])


# Prior art — SFF PS3 M2 (2026), Euclid (c. 300 BCE) planar distance.
# PS3 restricts a supplemental distribution to actual state or move changes.
# Unverified — lead to check "Elements I.47".
def changes(folder):
    data = rows(folder,'motion')
    changed = [(a,b) for a,b in zip(data,data[2:]) if (a['state'],a['move'])!=(b['state'],b['move'])]
    ds = []
    for a,b in changed:
        ds.append(max(float(np.hypot(b['joints'][k][0]-x,b['joints'][k][1]-y)) for k,(x,y) in a['joints'].items()))
    turns = load(folder/'m3.json')
    return dict(state_move_changes=len(changed),changes_in_blend=sum(bool(b['blend']) for a,b in changed),
                mean_max_joint_step=float(np.mean(ds)),peak=max(ds),reversals=len(turns['reversals']),
                incomplete=len(turns['incomplete']),states=Counter(r['state'] for r in data),
                max_plant_px=max(abs(r['plant']) for r in data),opacity_range=[min(r['opacity'] for r in data),
                                                                           max(r['opacity'] for r in data)])


# Prior art — Kovar, Schreiner and Gleicher (2002) stance contacts, SFF PS3 M5 (2026).
# PS3 conditions on forward root progress and the same support joint. No prior art known to me
# for this specific diagnostic. Unverified — lead to check "Kovar footskate cleanup 2002".
def support():
    gait = load(F/'gait.json')
    summary = []
    for case in gait:
        frames = case['frames']
        sign = case['direction']
        mins = []
        for a,b in zip(frames,frames[1:]):
            if a['stance']!=b['stance']:
                continue
            step = sign*(b['root']-a['root'])
            assert step>=-1e-9
            local = sign*((b['foot']-b['root'])-(a['foot']-a['root']))
            mins.append(max(0.,local))
            assert abs(b['foot']-a['foot'])+1e-9 >= mins[-1]
        summary.append(dict(character=case['character'],state=case['state'],direction=sign,
                            slip_mean=case['mean_slip_px'],slip_max=case['max_slip_px'],
                            nonreversing_peak_lower_bound=max(mins),lower_bound_tick=next(
                            b['tick'] for a,b in zip(frames,frames[1:]) if a['stance']==b['stance'] and
                            math.isclose(sign*((b['foot']-b['root'])-(a['foot']-a['root'])),max(mins)))))
    return summary


def audit(out):
    receipt = {}
    for key, get in [('sources',sources),('tests',tests),('trace',trace)]:
        result = get()
        receipt[key] = result
        print(key,{k:len(v) if isinstance(v,(list,dict)) else v for k,v in result.items()},flush=True)
    for folder in ARMS:
        result = dict(pacing=pacing(folder),motion=changes(folder))
        print(folder.name,result,flush=True)
        receipt[folder.name]=result
    receipt['support']=support()
    print('SUSTAINED',len(receipt['support']),max(receipt['support'],key=lambda r:r['slip_max']))
    save(out/'audit.json',receipt)


if __name__=='__main__':
    audit(setup(sys.argv[1]))
