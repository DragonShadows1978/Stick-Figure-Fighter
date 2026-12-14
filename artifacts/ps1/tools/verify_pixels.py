"""Read saved game frames, strips and sheet cells independently of the renderer."""
from collections import Counter
import ctypes as ct
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np


PS1 = Path('artifacts/ps1')
BASE, FINAL = PS1/'baseline', PS1/'final'
PALETTES = ('ivy', 'pyre', 'rush', 'zone')
MOVES = ('idle', 'run', 'jump', 'stance', 'block', 'hit', 'jab', 'roundhouse', 'hook', 'kick', 'uppercut')
SIDES = ('right', 'left')
KEYS = range(1, 9)
C = ct.CDLL('libcairo.so.2')
P = ct.c_void_p


# Prior art — Cairo (Worth & Packard 2005), NIST FIPS 180-4 (2015).
# PS1 rereads the saved BGR pixels independently. Unverified — lead to check "Cairo create_from_png", "FIPS 180-4".
def bind(name, result, arg=P):
    f = getattr(C, 'cairo_'+name)
    f.argtypes, f.restype = [arg], result
    return f


load_png = bind('image_surface_create_from_png', P, ct.c_char_p)
status = bind('surface_status', ct.c_int)
width = bind('image_surface_get_width', ct.c_int)
height = bind('image_surface_get_height', ct.c_int)
stride = bind('image_surface_get_stride', ct.c_int)
fmt = bind('image_surface_get_format', ct.c_int)
data = bind('image_surface_get_data', P)
release = bind('surface_destroy', None)


def png(path, expected=(1280, 720)):
    handle = load_png(os.fsencode(path))
    try:
        assert handle and not status(handle) and fmt(handle) in (0, 1), path
        w, h = width(handle), height(handle)
        assert (w, h) == expected, (path, w, h)
        storage = ct.string_at(data(handle), stride(handle) * h)
        return np.frombuffer(storage, dtype='u1').reshape(h, -1)[:, :w*4].reshape(h, w, 4)[..., :3]
    finally:
        if handle:
            release(handle)


def digest(crop):
    return sha256(crop.tobytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


# Prior art — SFF rig.js (2026) eye marker, W3C SVG 1.1 (2011) round line caps.
# PS1 samples expected marker and supporting cap positions. Unverified — lead to check "SVG 1.1 stroke-linecap".
def samples(crop, svg, facing):
    root = ET.parse(svg).getroot()
    head, eye = root.findall('{*}circle')
    lines = root.findall('{*}line')
    assert len(lines) == 14
    bottom, toe = max((float(lines[i].get('y'+j)) + float(lines[i].get('stroke-width'))/2,
                       float(lines[i].get('x'+j))) for i in (2,10) for j in ('1','2'))
    column = lambda x: int(86 + (.75 if facing == 'right' else -.75)*x)
    ink = np.array(list(bytes.fromhex(eye.get('fill')[1:]))[::-1], dtype=int)
    ex = float(eye.get('cx'))
    opposite = 2 * float(head.get('cx')) - ex
    ey = int(157 + .75 * (float(eye.get('cy')) - bottom))
    near = np.abs(crop[ey, column(ex)] - ink).sum()
    far = np.abs(crop[ey, column(opposite)] - ink).sum()
    return near < far, crop[156, column(toe)].tolist(), crop[161, column(toe)].tolist()


def sheets(folder):
    final = folder == FINAL
    manifest = read(folder/'g2.json')
    pairs = set(product(PALETTES, MOVES if final else MOVES[:8]))
    assert pairs == set(map(tuple,manifest['pairs']))
    assert manifest['mapped_cells'] == 16*len(pairs)
    rows = manifest['cells']
    cells = {(r['palette'],r['move'],r['key'],r['facing']):r for r in rows}
    assert len(cells) == len(rows) == 704
    assert set(cells) == set(product(PALETTES,MOVES,KEYS,SIDES))
    assert set((folder/'g2_frames').glob('*.png')) == {folder/r['game'] for r in rows}
    assert set(folder.glob('g2_*.png')) == {folder/r['sheet'] for r in rows}
    eye_disagreements, sole_same = [], []
    refs, frames = {}, set()
    for palette in PALETTES:
        sheets = {f:png(folder/f'g2_{palette}_{f}.png',(3038,2080)) for f in SIDES}
        for move, key in product(MOVES, KEYS):
            source = f'g2_frames/{palette}_{move}_f{key:02}.png'
            svg = f'Full_Assets/sprites/{palette}/frames/{move}_f{key:02}.svg'
            assert Path(svg).is_file()
            raw = png(folder/source)
            frames.add(source)
            for facing, x in zip(SIDES,(344,764)):
                uid = palette, move, key, facing
                row = cells[uid]
                assert row['game'] == source and row['reference'] == svg
                assert row['sheet'] == f'g2_{palette}_{facing}.png'
                assert row['mapped'] == ((palette, move) in pairs)
                assert row['resolved'] == (move if final else None)
                assert row['changed_pixels'] > 0
                assert row['game_xywh'] == [x, 393, 172, 172]
                sx, sy = 138 + (key-1)*362, 82 + MOVES.index(move)*180
                assert row['sheet_xy'] == [sx, sy]
                sheet = sheets[facing]
                game = raw[393:565, x:x+172]
                assert np.array_equal(sheet[sy:sy+172, sx:sx+172], game), uid
                assert digest(game) == row['game_bgr_sha256']
                reference = sheet[sy:sy+172, sx+174:sx+346]
                assert not np.array_equal(reference,game) and np.any(reference[:157] != (41,28,21))
                if facing == 'right':
                    refs[svg] = digest(reference)
                else:
                    assert digest(reference[:, ::-1]) == refs[svg]
                if final:
                    marked, on, below = samples(game,svg,facing)
                    if not marked:
                        eye_disagreements.append(uid)
                    if on == below:
                        sole_same.append(uid)
    print(folder,'pairs',len(pairs),'raw frames',len(frames),'mapped crops',manifest['mapped_cells'],
          'verified game crops',len(cells),'mirrored reference pairs',len(refs))
    print('fighter deltas vs controls',min(r['changed_pixels'] for r in rows),'to',max(r['changed_pixels'] for r in rows),
          'lowest changed y',Counter(r['bounds_xyxy'][3] for r in rows))
    if final:
        print('diagnostics only, expected facing dot not closer to eye ink than opposite',eye_disagreements)
        print('diagnostics only, sole probe same color as below deck',sole_same)
    return refs


def strips(folder):
    records = read(folder/'motion.json')
    assert len(records) == 84
    assert {folder/r['game'] for r in records} == set((folder/'motion_frames').glob('*.png'))
    for action,n,box in [('run',28,[399,390,258,188]), ('jump',56,[551,190,178,385])]:
        x,y,w,h = box
        sheet = png(folder/f's3_{action}.png',(32+(w+5)*7,64+n//7*(h+28)))
        seq = [r for r in records if r['action'] == action]
        assert [r['tick'] for r in seq] == list(range(1,n+1))
        for i,r in enumerate(seq):
            assert r['xywh'] == box and r['game'] == f'motion_frames/{action}_{i+1:03}.png'
            frame = png(folder/r['game'])
            crop = frame[y:y+h,x:x+w]
            assert digest(crop) == r['crop_bgr_sha256']
            sx,sy = 16+(i%7)*(w+5),67+(i//7)*(h+28)
            assert np.array_equal(crop,sheet[sy:sy+h,sx:sx+w])
        print(folder,action,'consecutive crops',len(seq),'distinct',len(set(r['crop_bgr_sha256'] for r in seq)),
              'states',Counter(r['state'] for r in seq))
    return [{k:v for k,v in r.items() if k!='crop_bgr_sha256'} for r in records]


def sequence(folder):
    count = 63 if folder == BASE else 132
    frames = sorted((folder/'capture').glob('*.png'))
    assert frames == [folder/f'capture/{n:03}.png' for n in range(1, count+1)]
    for f in frames:
        game = png(f)
        assert game.max() != game.min()
    print(folder,'combat PNGs',len(frames),'1280 x 720')
    if folder == FINAL:
        capture = read(folder/'capture.json')
        assert [r['tick'] for r in capture] == list(range(1,133))
        assert [folder/r['game'] for r in capture] == frames
        print('spark ticks',[r['tick'] for r in capture if 'HIT_SPARK' in r['effects']],
              'projectile ticks',sum(r['projectiles']>0 for r in capture))
        print('combat states',Counter(s for r in capture for s in r['states']))
    a = png(folder/'arena_battlefield.png')
    b = png(folder/'arena_final_destination.png')
    assert not np.array_equal(a,b)
    print(folder,'distinct stage PNGs',2,'total PNGs',len(list(folder.rglob('*.png'))))


if __name__ == '__main__':
    assert sheets(BASE) == sheets(FINAL)
    print('all reference tiles identical between arms')
    assert strips(BASE) == strips(FINAL)
    print('all motion positions, velocities, states, tick order and crop coordinates identical')
    sequence(BASE)
    sequence(FINAL)
    print('Pixel readback complete')
