"""Compose the David review sheets and D4 reel from completed game captures."""
from collections import defaultdict
import math
import sys

from runtime import BASE, SIZE, art, digest, load, paste, pixels, png, save, setup
from capture import CHARACTERS, MOVES, movie
from gates import rows

PALETTES = {'rush': (255, 91, 89), 'zone': (69, 178, 255), 'ivy': (113, 210, 123), 'pyre': (255, 151, 68)}
FACING = ('right', 'left')
DARK, LIGHT, DIM, MINT = (10, 13, 24), (238, 242, 255), (155, 172, 197), (92, 236, 210)
SLATE = (39, 47, 68)
SAMPLES = (0, .16, .30, .43, .55, .66, .82, 1)


def label(c, x, y, text, size, color=LIGHT, align=0):
    c.color(color)
    c.text(x, y, text, size, True, align)


def box(c, x, y, w, h, color):
    c.color(color)
    c.rect(x, y, w, h)


# Prior art — SFF app.jsx SpriteLibrary (2026) contact sheets and Cairo (Worth & Packard 2005).
# PS2 pairs presented game crops by character, direction, move and tick.
# Unverified — lead to check "Cairo image surface PNG". No prior art known to me for these exact layouts.
def recordings(out):
    groups = defaultdict(list)
    for a, b in zip(rows(BASE, 'pair_draws'), rows(out, 'pair_draws'), strict=True):
        assert all(a[k] == b[k] for k in ('shot', 'u', 'player', 'palette', 'state_frame', 'move', 'anchor', 'tick'))
        assert a['renderer'] == 'sprites' and b['renderer'] == 'rig'
        groups[b['palette'], b['move'], b['player']].append(b)
    assert len(groups) == 88
    return groups


def rect(row, w, h, bottom):
    x, y = row['anchor']
    return [round(x) - w//2, round(y) - h + bottom, w, h]


def crop(origin, shot, area):
    x, y, w, h = area
    frame = pixels(origin / shot)
    assert frame.shape[:2] == SIZE[::-1]
    return frame[y:y+h, x:x+w].copy()


def sheets(out):
    groups = recordings(out)
    w, h, start, pitch = 180, 182, 180, 376
    cells = []
    for p, ink in PALETTES.items():
        for player, side in enumerate(FACING):
            name = f'sheet_{p}_{side}.png'
            c = art.Surface(start + 8*pitch + 12, 132 + len(MOVES)*(h+8))
            c.clear(DARK)
            box(c, 0, 0, c.pixels.shape[1], 5, ink)
            label(c, 24, 53, CHARACTERS[p], 30, ink)
            label(c, start, 52, f'{p.upper()}    /    FACING {side.upper()}', 23)
            label(c, 790, 52, 'PS1   Baked sprites      /      PS2   Live rig', 21, DIM)
            label(c, start+8*pitch-14, 50, 'STICK FIGURE FIGHTER     /     60 FPS     /     1:1 GAME PIXELS', 17, DIM, 1)
            label(c, 24, 102, 'MOVE', 14, DIM)
            for col, u in enumerate(SAMPLES):
                x = start + col*pitch
                label(c, x, 103, 'PS1', 15, DIM)
                label(c, x+w+4, 103, 'PS2', 15, MINT)
                label(c, x+w-4, 103, f'{u*100:.0f}%', 14, LIGHT, 1)
                box(c, x+w+50, 96, w-52, 2, SLATE)
                box(c, x+w+50, 96, (w-52)*u, 2, ink)
            for k, move in enumerate(MOVES):
                seq = groups[p, move, player]
                y = 116 + k*(h+8)
                label(c, 24, y+80, f'{k+1:02}', 14, ink)
                label(c, 24, y+104, move.upper(), 17)
                label(c, 24, y+130, f'{len(seq)} ticks', 13, DIM)
                for col, u in enumerate(SAMPLES):
                    row = min(seq, key=lambda r: abs(r['u'] - u)) if u < 1 else seq[-1]
                    area = rect(row, w, h, 20)
                    for arm, origin in enumerate((BASE, out)):
                        x = start + col*pitch + arm*(w+4)
                        shot = row['shot']
                        data = crop(origin, shot, area)
                        paste(c, data, x, y)
                        cells.append(dict(sheet=name, palette=p, move=move, facing=side, desired=u,
                                          u=row['u'], tick=row['tick'], arm=('PS1', 'PS2')[arm],
                                          game=str((origin / shot).relative_to(out.parent)), xywh=area,
                                          sheet_xy=[x,y], bgr_sha256=digest(data[..., :3].tobytes())))
            png(out / name, c)
            print(name, flush=True)
    save(out / 'cells.json', dict(cells=cells, count=len(cells)))
    print('SHEETS', len(cells), 'cells')


# Prior art — SFF PS1/PS2 captured game frames (2026), FFmpeg (Bellard et al. 2000).
# PS2 uses four displays per captured frame in quarter-speed passages.
# Unverified — lead to check "FFmpeg rawvideo framerate".
def reel(out):
    groups = recordings(out)
    folder = out / 'reel_frames'
    folder.mkdir()
    sections = []
    count = 0
    with movie(out / 'move_reel.mp4') as send:
        for index, move in enumerate(MOVES):
            paths = [groups[p, move, int(i>=2)] for i,p in enumerate(PALETTES)]
            longest = max(map(len, paths))
            width, height = 268, 210
            panels = [[tuple(crop(src, r['shot'], rect(r, width, height, 34)) for src in (BASE,out))
                       for r in seq] for seq in paths]
            for factor, title, cycles in ((1, '1×    NORMAL', math.ceil(100/longest)), (4, '¼×    SLOW', 1)):
                c = art.Surface(*SIZE)
                c.clear(DARK)
                label(c, 36, 42, 'STICK FIGURE FIGHTER     /     MOVE REEL', 14, DIM)
                label(c, 36, 106, f'{index+1:02}', 44, MINT)
                label(c, 128, 106, move.title(), 50)
                label(c, 1240, 93, title, 26, LIGHT, 1)
                for j in range(len(MOVES)):
                    box(c, 36+j*110, 130, 104, 3, MINT if j == index else SLATE)
                for j, (palette, color) in enumerate(PALETTES.items()):
                    x = 136 + j*280
                    box(c, x, 160, 5, 16, color)
                    label(c, x+16, 174, CHARACTERS[palette], 17, color)
                    label(c, x+width, 174, palette.upper(), 13, DIM, 1)
                for i, (name, subtitle, color) in enumerate((('PS1', 'Sprites', DIM), ('PS2', 'Live rig', MINT))):
                    y = 192 + i*222
                    label(c, 36, y+103, name, 23, color)
                    label(c, 36, y+128, subtitle, 14, LIGHT)
                label(c, 36, 685, f'{index+1:02}  /  11', 16, DIM)
                label(c, 1240, 685, '60 FPS', 14, DIM, 1)
                section = dict(move=move, speed=1/factor, start=count, cycles=cycles, ticks=longest,
                               frames=factor*longest*cycles, sources={})
                for p, seq in zip(PALETTES, paths):
                    section['sources'][p] = dict(player=seq[0]['player'], shots=[r['shot'] for r in seq],
                                                  xywh=[rect(r, width, height, 34) for r in seq])
                for t in range(cycles * longest):
                    tick = t % longest
                    for j, pair in enumerate(panels):
                        for i, data in enumerate(pair[min(tick, len(pair)-1)]):
                            paste(c, data, 136 + j*280, 192 + i*222)
                    box(c, 136, 677, 1010, 3, SLATE)
                    box(c, 136, 677, 1010*(tick+1)/longest, 3, MINT)
                    if t == longest//2:
                        name = f'reel_frames/{index+1:02}_{move}_{factor}.png'
                        png(out / name, c)
                        section.update(still=name, still_frame=count)
                    c.flush()
                    for _ in range(factor):
                        send(c.pixels)
                        count += 1
                sections.append(section)
            print('REEL', move, count, flush=True)
    save(out / 'move_reel.json', dict(transport=load(out / 'pairs.json')['transport'], fps=60, frames=count,
         resolution=SIZE, duration_s=count/60, sections=sections, rows=['baseline','delivery']))
    print('REEL frames', count, 'seconds', count/60)


if __name__ == '__main__':
    dict(sheets=sheets, reel=reel)[sys.argv[1]](setup(sys.argv[2]))
