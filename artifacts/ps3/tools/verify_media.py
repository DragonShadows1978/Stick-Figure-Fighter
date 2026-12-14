"""Check the two video files, source sequences and PNG cells."""
from collections import Counter, defaultdict
import json
from struct import unpack_from
import sys

from stagekit import BASE, PS3, ROOT, SIZE, TICKS, digest, load, pixels, save, setup

F = PS3/'final'
PAIRS = {tuple(row) for row in load(ROOT/'artifacts/ps1/final/g2.json')['pairs']}
NAMES = ('rush', 'zone', 'pyre', 'ivy')
SOURCES = {'PS1': BASE, 'PS3': F}


# Prior art — ISO/IEC 14496-12 and -15 (2022) boxes and samples, ITU-T H.264 (2003) NAL types.
# PS3 checks one AVC track and a constant sample clock. Unverified — lead to check
# "ISO BMFF stts mdhd stsz", "14496-15 AVC", "H.264 NAL unit type".
def boxes(data):
    i = 0
    groups = {}
    while i < len(data):
        size, name = unpack_from('>I4s', data, i)
        assert 8 <= size <= len(data)-i and name not in groups
        groups[name] = data[i+8:i+size]
        i += size
    assert i == len(data)
    return groups


def video(name, expected):
    b = memoryview((F/name).read_bytes())
    outer = boxes(b)
    assert list(outer).index(b'moov') < list(outer).index(b'mdat')
    track = boxes(boxes(outer[b'moov'])[b'trak'])
    mdia = boxes(track[b'mdia'])
    assert mdia[b'hdlr'][8:12] == b'vide' and mdia[b'mdhd'][0] == 0
    clock, duration = unpack_from('>II', mdia[b'mdhd'], 12)
    table = boxes(boxes(mdia[b'minf'])[b'stbl'])
    desc = table[b'stsd']
    assert desc[12:16]==b'avc1' and unpack_from('>HH',desc,40) == SIZE
    runs, samples, delta = unpack_from('>III',table[b'stts'],4)
    assert runs == 1 and clock == 60*delta and samples == expected and duration == samples*delta
    sizes = table[b'stsz']
    assert unpack_from('>II',sizes,4)==(0,expected)
    lengths = unpack_from(f'>{samples}I',sizes,12)
    data = outer[b'mdat']
    assert len(data)==sum(lengths)
    hist = Counter()
    cursor = 0
    for size in lengths:
        end = cursor+size
        kinds = []
        while cursor < end:
            n = unpack_from('>I',data,cursor)[0]
            assert n > 0 and cursor+4+n <= end
            kinds.append(data[cursor+4]&31)
            cursor += 4+n
        assert cursor == end and (1 in kinds or 5 in kinds)
        hist.update(kinds)
    assert cursor == len(data) and hist[5] >= 1
    print(name,samples,'samples with slices',clock/delta,'fps',duration/clock,'s',SIZE,flush=True)
    return dict(path=name, bytes=len(b), sha256=digest(b), size=SIZE, sample_type='avc1',
                video_samples=samples, timescale=clock, sample_delta=delta, fps=clock/delta,
                seconds=duration/clock, mdat_bytes=len(data), nal_types=hist, faststart=True)


def images():
    counts = {}
    for path in SOURCES.values():
        m = load(path/'match.json')
        frames = m['frame_bgrx_sha256']
        assert len(frames) == TICKS and m['frames']==TICKS and m['fps']==60
        stills = sorted((path/'match_frames').glob('*.png'))
        for file in stills:
            frame = pixels(file)
            assert frame.shape==(720,1280,4) and digest(frame)==frames[int(file.stem)-1]
        counts[path.name] = len(stills)
    modes = load(F/'flags.json')
    for row in modes:
        image = pixels(F/row['shot'])
        assert digest(image)==row['frame_bgrx_sha256'][row['shot_tick']-1]
        if 'reference' in row:
            assert row['frame_bgrx_sha256']==load(PS3/row['reference']/'match.json')['frame_bgrx_sha256']
    counts['cli'] = len(modes)
    print('MATCH/CLI STILLS',counts,flush=True)
    return counts


def region(frame, x, y, w, h):
    x1, y1 = x+w, y+h
    assert 0 <= x < x1 <= frame.shape[1] and 0 <= y < y1 <= frame.shape[0]
    return digest(frame[y:y1,x:x1,:3].tobytes())


# Prior art — SFF PS3 L16 (2026) game capture index. Cairo (Worth and Packard 2005) and
# SHA-256 (NIST 2015) for native BGR. Unverified — lead to check "Cairo PNG", "FIPS 180-4".
def sources():
    by_key = {}
    cond = {}
    for arm, path in SOURCES.items():
        drawings = [json.loads(line) for line in (path/'pair_draws.jsonl').read_text().splitlines()]
        assert len(drawings)==4080
        paths = set()
        for row in drawings:
            key = row['palette'], row['move'], ('left','right')[row['facing_right']], row['tick']
            assert (arm,*key) not in by_key
            shot = path/row['shot']
            assert shot.parent == path/'pair_frames' and shot.is_file()
            by_key[arm,*key] = shot
            paths.add(shot)
            record = (row['position'],row['floor'],row['state'],row['clock_phase'],row['shot'])
            assert cond.setdefault(key,record)==record
        assert len(paths)==2130 and paths==set((path/'pair_frames').glob('*.png'))
    assert len(cond)==4080
    return by_key


def sheets(lookup):
    index = load(F/'cells.json')
    cells = index['cells']
    assert len(cells)==index['count']==1496
    grouped = defaultdict(list)
    slots = set()
    for old, new in zip(cells[::2],cells[1::2],strict=True):
        assert old['arm']=='PS1' and new['arm']=='PS3' and old['bgr_sha256']!=new['bgr_sha256']
        assert all(old[k]==new[k] for k in ('sheet','move','palette','direction','tick','crop'))
        assert new['sheet_xy']==[old['sheet_xy'][0]+220,old['sheet_xy'][1]]
    for c in cells:
        key = c['sheet'],*c['sheet_xy']
        assert key not in slots
        slots.add(key)
        grouped[c['sheet']].append(c)
    assert len(grouped)==9
    sources = defaultdict(list)
    detailed, overview = Counter(), Counter()
    for name, rows in grouped.items():
        page = pixels(F/name)
        for c in rows:
            pair = c['palette'], c['move']
            arm, side = c['arm'], c['direction']
            path = lookup[arm,*pair,side,c['tick']]
            assert ROOT/c['game']==path and pair in PAIRS
            sources[path].append((c['crop'],c['bgr_sha256']))
            assert region(page,*c['sheet_xy'],*c['crop'][2:])==c['bgr_sha256']
            if name=='overview.png':
                overview[pair,arm] += 1
            else:
                assert name==f'sheet_{pair[0]}_{side}.png'
                detailed[pair,arm,side] += 1
    assert detailed=={(p,a,d):8 for p in PAIRS for a in SOURCES for d in ('left','right')}
    assert overview=={(p,a):1 for p in PAIRS for a in SOURCES}
    for path, tests in sources.items():
        image = pixels(path)
        assert image.shape==(720,1280,4)
        for area, want in tests:
            assert region(image,*area)==want
    print('SHEETS',len(grouped),'pairs',len(PAIRS),'native BGR crops',len(cells),'sources',len(sources),flush=True)
    return dict(native_matches=len(cells), unique_sources=len(sources), pairs=len(PAIRS),
                sheets={name:len(rows) for name,rows in grouped.items()})


def reel(lookup):
    info = load(F/'move_reel.json')
    seen = Counter()
    offset = panels = 0
    timeline = []
    for section in info['sections']:
        assert offset == section['start_frame']
        speed, move = section['speed'], section['move']
        factor = {1:1,.25:4}[speed]
        limit = section['source_ticks']
        assert limit==max(len(s['shots']) for s in section['sources'].values())
        assert section['frames']==limit*section['cycles']*factor
        offset += section['frames']
        still = pixels(F/section['still'])
        assert still.shape==(720,1280,4)
        moment = section['still_frame']-section['start_frame']
        assert 0 <= moment < section['frames'] and moment%factor==0
        timeline.append(dict(move=move,speed=speed,start=section['start_frame'],end_exclusive=offset,
                             cycles=section['cycles'],max_ticks=limit))
        assert tuple(section['sources'])==NAMES
        for col,(p,s) in enumerate(section['sources'].items()):
            side = s['direction']
            seen[(p,move),speed] += 1
            shots = s['shots']
            for i,(shot,area) in enumerate(zip(shots,s['crops'],strict=True)):
                x,y,w,h=area
                assert (w,h)==(276,248) and 0 <= x <= 1280-w and 0 <= y <= 720-h
                for arm,path in SOURCES.items():
                    assert lookup[arm,p,move,side,i]==path/shot
            j = min(moment//factor%limit,len(shots)-1)
            for row,(arm,path) in enumerate(SOURCES.items()):
                assert (arm,p,move,side,len(shots)) not in lookup
                assert region(still,128+284*col,148+row*256,276,248)==region(pixels(path/shots[j]),*s['crops'][j])
                panels+=1
    assert seen=={(pair,v):1 for pair in PAIRS for v in (1,.25)}
    assert offset==info['frames']==3399 and len(timeline)==22
    print('REEL',len(seen),'pairs by speed',panels,'native still panels',offset,'frames',flush=True)
    return dict(frames=offset,pairs_at_both_speeds=len(seen)//2,panels_verified=panels,timeline=timeline)


if __name__=='__main__':
    out = setup(sys.argv[1])
    shots = sources()
    clips = [video('clip_match.mp4',TICKS),video('move_reel.mp4',load(F/'move_reel.json')['frames'])]
    save(out/'media.json',dict(videos=clips,stills=images(),sheets=sheets(shots),reel=reel(shots)))
