"""PS3 review sheets and move reel from the presented game images."""
from collections import defaultdict
from functools import lru_cache
from math import ceil
import sys

import numpy as np

from stagekit import BASE, PS3, ROOT, SIZE, art, digest, load, paste, pixels, png, save, setup
from capture import CHARACTERS, MOVES, PAIRS, movie
from measure import rows


DELIVERY = PS3 / 'final'
PALETTES = {'rush': (255, 94, 95), 'zone': (79, 175, 255), 'pyre': (255, 155, 74), 'ivy': (114, 213, 136)}
DIRECTIONS = ('right', 'left')
DARK, SILVER, WHITE = (10, 13, 25), (158, 174, 202), (242, 246, 255)
MINT, RULE = (89, 233, 206), (43, 53, 76)
PHASES = (0., .16, .3, .43, .55, .68, .82, 1.)
OVERVIEW = dict(idle=.5, stance=.5, run=.33, jump=.55, jab=.55, hook=.43, uppercut=.57,
                kick=.55, roundhouse=.55, block=.5, hit=.5)


def label(c, x, y, s, size=16, color=WHITE, align=0, bold=True):
    c.color(color)
    c.text(x, y, s, size, bold, align)


def rect(c, x, y, w, h, ink):
    c.color(ink)
    c.rect(x, y, w, h)


# Prior art — SFF PS2 review.py and app.jsx SpriteLibrary (2026). PS3 matches simulation coordinates
# and game ticks even when stance compensation and distance phase differ.
def recordings():
    a, b = (load(path/'pairs.json') for path in (BASE, DELIVERY))
    assert a['groups'] == b['groups'] and a['pairs'] == b['pairs'] == [list(p) for p in sorted(PAIRS)]
    grouped = defaultdict(list)
    for old, new in zip(rows(BASE, 'pair_draws'), rows(DELIVERY, 'pair_draws'), strict=True):
        assert old['renderer'] == 'sprites' and new['renderer'] == 'rig'
        for field in ('shot', 'position', 'floor', 'clock_phase', 'state', 'tick', 'attack_frame',
                      'state_frame', 'player', 'move', 'palette', 'facing_right'):
            assert old[field] == new[field], (field, old['shot'])
        assert old['facing_scale'] == new['facing_scale'] == (1 if new['player']==0 else -1)
        grouped[new['palette'], new['move'], new['player']].append(new)
    assert grouped.keys() == {(p,m,i) for p,m in PAIRS for i in range(2)}
    for seq in grouped.values():
        assert [s['tick'] for s in seq] == list(range(len(seq)))
    assert sum(map(len, grouped.values())) == a['samples'] == b['samples']
    return grouped


@lru_cache(maxsize=4)
def frame(path):
    image = pixels(path)
    assert image.shape == (*SIZE[::-1],4)
    return image


def crop(path, area):
    x, y, w, h = area
    assert 0 <= x <= SIZE[0]-w and 0 <= y <= SIZE[1]-h
    return frame(path)[y:y+h, x:x+w].copy()


def choose(seq, phase):
    if seq[0]['move']=='run':
        return seq[round((len(seq)-1)*phase)]
    return min(seq, key=lambda row: abs(row['clock_phase']-phase)) if phase < 1 else seq[-1]


def proof_pair(c, name, cells, row, xy):
    x, y = xy
    w, h = 216, 204
    area = [round(row['position'][0])-w//2, round(row['floor'])-180, w, h]
    hashes = []
    for i, origin in enumerate((BASE,DELIVERY)):
        path = origin / row['shot']
        image = crop(path,area)
        dst = x+i*(w+4)
        paste(c,image,dst,y)
        hashes.append(digest(image[...,:3].tobytes()))
        cells.append(dict(sheet=name, move=row['move'], palette=row['palette'],
                          direction=DIRECTIONS[row['player']], tick=row['tick'], arm=('PS1','PS3')[i],
                          phase=row['phase' if i else 'clock_phase'], game=str(path.relative_to(ROOT)),
                          crop=area, sheet_xy=[dst,y], bgr_sha256=hashes[-1]))
    assert hashes[0] != hashes[1], (name, row['shot'])


# Prior art — Cairo (Worth & Packard 2005) PNG path, PS2 review.py (SFF 2026).
# PS3 pairs native crops with an additional all-palette summary. Unverified — lead to check "Cairo PNG".
def sheet(out, groups, palette=None, player=0, preview=False):
    overview = palette is None
    name = 'overview.png' if overview else f'sheet_{palette}_{DIRECTIONS[player]}.png'
    cells = []
    cols = 4 if overview else 8
    first, pitch, height = 182, 452, 216
    width = first+pitch*cols+8
    moves = MOVES[:3] if preview else MOVES
    c = art.Surface(width, 145+len(moves)*height)
    c.clear(DARK)
    ink = MINT if overview else PALETTES[palette]
    rect(c, 0, 0, width, 5, ink)
    label(c, 24, 36, 'STICK FIGURE FIGHTER     /     60 FPS', 14, SILVER)
    heading = 'Move comparison' if overview else CHARACTERS[palette].title()+'    /    '+DIRECTIONS[player]+' facing'
    label(c, 24, 77, heading, 32)
    caption = 'PS1   Before      /      PS3   Live rig' if overview else 'PS1   Before      /      PS3   Live rig      /      '+palette.upper()+' PALETTE'
    label(c, width-24, 46, caption, 21, WHITE, 1)
    desc = 'Same game tick in each pair    ·    Native pixels' if overview else (
        'PS1 move phase    ·    Run uses elapsed ticks    ·    Same game tick in each pair    ·    Native pixels')
    label(c, width-24, 77, desc, 17, SILVER, 1, False)
    rect(c, 24, 93, width-48, 1, RULE)
    label(c, 24, 124, 'MOVE', 14, SILVER)
    for col in range(cols):
        x = first + pitch*col
        if overview:
            key = tuple(PALETTES)[col]
            top = CHARACTERS[key] if key in ('rush','zone') else CHARACTERS[key]+'  /  '+key.upper()
            color = PALETTES[key]
        else:
            top = f'{PHASES[col]*100:.0f}%'
            color = ink
        label(c, x+4, 124, 'PS1', 15, SILVER)
        label(c, x+218, 124, top, 17, color, .5)
        label(c, x+432, 124, 'PS3', 15, MINT, 1)
    for k, move in enumerate(moves):
        y = 136+k*height
        label(c, 24, y+82, f'{k+1:02}', 14, ink)
        label(c, 24, y+111, move.title(), 20)
        if not overview:
            label(c, 24, y+140, f'{len(groups[palette,move,player])} ticks', 15, SILVER, 0, False)
        for col in range(cols):
            if overview:
                p, side, phase = tuple(PALETTES)[col], col%2, OVERVIEW[move]
            else:
                p, side, phase = palette, player, PHASES[col]
            row = choose(groups[p,move,side],phase)
            proof_pair(c,name,cells,row,(first+pitch*col,y))
    png(out/name,c)
    print(name, len(cells), 'cells', flush=True)
    return cells


def sheets(out, groups):
    cells = sheet(out, groups)
    for p in PALETTES:
        for side in range(2):
            cells.extend(sheet(out, groups, p, side))
    index = dict(cells=cells, detailed=44*2*8*2, overview=44*2, count=len(cells))
    assert len(cells)==index['detailed']+index['overview']
    save(out/'cells.json',index)


# Prior art — SFF PS2 review reel (2026) and FFmpeg raw video (Bellard et al. 2000).
# PS3 uses identical windows for each before/after pair and holds full captured frames for quarter speed.
# Unverified — lead to check "FFmpeg rawvideo framerate".
W, H, X, Y = 276, 248, 128, 148
DX, DY = 284, 256


def reel_area(row, seq):
    x = row['position'][0]
    y = 353
    if row['move'] == 'jump':
        y = 324-.56*(550-row['floor'])
    if row['move'] == 'run':
        middle = (seq[0]['position'][0]+seq[-1]['position'][0])*.5
        x += .30*(middle-x)
    return [round(x)-W//2, round(y), W, H]


def layout(index, move, factor):
    c = art.Surface(*SIZE)
    c.clear(DARK)
    label(c, 24, 32, 'STICK FIGURE FIGHTER    /    MOVE REEL', 14, SILVER)
    label(c, 24, 86, f'{index+1:02}', 40, MINT)
    label(c, X, 86, move.title(), 47)
    label(c, 1256, 32, '60 FPS', 14, SILVER, 1)
    label(c, 1256, 81, '1×    Normal speed' if factor==1 else '¼×    Quarter speed', 26, WHITE, 1)
    rect(c, 24, 105, 1232, 1, RULE)
    for j, (p,color) in enumerate(PALETTES.items()):
        x = X+j*DX
        rect(c,x,120,5,16,color)
        label(c,x+14,135,CHARACTERS[p],17,color)
        if p not in ('rush','zone'):
            label(c,x+W,134,p.upper()+' PALETTE',12,SILVER,1)
    for j,(tag,term,short,col) in enumerate((('BEFORE','PS1','Sprites',SILVER),('AFTER','PS3','Live rig',MINT))):
        y=Y+j*DY
        rect(c,24,y+75,24,3,col)
        label(c,24,y+101,tag,13,col)
        label(c,24,y+136,term,28,WHITE)
        label(c,24,y+164,short,15,SILVER,0,False)
    label(c,24,692,f'{index+1:02} / {len(MOVES)}',15,SILVER)
    for k in range(len(MOVES)):
        rect(c,X+k*103,684,97,4,MINT if k==index else RULE)
    return c


def compose(c, source, tick):
    for col, seq in enumerate(source):
        pair = seq[min(tick,len(seq)-1)]
        for j, image in enumerate(pair):
            paste(c,image,X+col*DX,Y+j*DY)
        ratio = min(1,(tick+1)/len(seq))
        rect(c,X+col*DX,659,W,2,RULE)
        rect(c,X+col*DX,659,ratio*W,2,tuple(PALETTES.values())[col])
    c.flush()


def chapter(groups, move):
    sources = [groups[p,move,i%2] for i,p in enumerate(PALETTES)]
    info = {}
    for rows_ in sources:
        head = rows_[0]
        info[head['palette']] = dict(direction=DIRECTIONS[head['player']], shots=[r['shot'] for r in rows_],
                                     crops=[reel_area(r,rows_) for r in rows_])
    return info


def read_pair(s, tick):
    i = min(tick,len(s['shots'])-1)
    return tuple(crop(src/s['shots'][i],s['crops'][i]) for src in (BASE,DELIVERY))


def preview(out, groups):
    sheet(out,groups,preview=True)
    for move in ('jump','uppercut','run','roundhouse'):
        index = MOVES.index(move)
        info = chapter(groups,move)
        c = layout(index,move,4)
        tick = max(len(s['shots']) for s in info.values())//2 if move != 'uppercut' else 5
        compose(c,[[read_pair(s, tick)]*len(s['shots']) for s in info.values()],tick)
        png(out/f'preview_{move}.png',c)


def reel(out,groups):
    folder = out / 'reel_frames'
    folder.mkdir()
    sections, count = [], 0
    with movie(out/'move_reel.mp4') as send:
        for index, move in enumerate(MOVES):
            info = chapter(groups,move)
            longest = max(len(s['shots']) for s in info.values())
            panels = [[] for s in info]
            for i in range(longest):
                for col, s in enumerate(info.values()):
                    if i < len(s['shots']):
                        panels[col].append(read_pair(s,i))
            for factor,cycles in ((1,ceil(96/longest)),(4,1)):
                c = layout(index,move,factor)
                start = count
                record = dict(move=move, speed=1/factor, cycles=cycles, start_frame=start,
                              source_ticks=longest, sources=info, frames=longest*factor*cycles)
                moment = int(longest*.39) if move not in ('run','jump') else longest//2
                for i in range(longest*cycles):
                    compose(c,panels,i%longest)
                    if i == moment:
                        path = folder/f'{index+1:02}_{move}_{factor}.png'
                        png(path,c)
                        record.update(still=str(path.relative_to(out)),still_frame=count)
                    for _ in range(factor):
                        send(c.pixels)
                        count += 1
                assert count == start+record['frames']
                sections.append(record)
            print('REEL',move,count,flush=True)
    save(out/'move_reel.json',dict(transport=load(DELIVERY/'pairs.json')['transport'], resolution=SIZE,
         fps=60, frames=count, seconds=count/60, rows=['baseline','final'], sections=sections))
    print('REEL',len(sections),'sections',count,'frames',count/60,'seconds')


if __name__ == '__main__':
    task, folder = sys.argv[1:]
    dict(sheets=sheets,reel=reel,preview=preview)[task](setup(folder),recordings())
