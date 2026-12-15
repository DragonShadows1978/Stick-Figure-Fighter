"""PS5_G_A2: out_of_tilt stop filmstrips from the reel on :2, Current (rule off) over Proposed, for the seat's own look."""
import json
import sys

import numpy as np

from stagekit import PS3, digest, launch, load, pixels, png, save, setup
import fighter_gait
from reel import play

WINDOW = 551, 593
EVERY = 2
SECTION = 656
CW, CH = 150, 190
NAMES = ('RUSH', 'ZONE', 'GRAB', 'FLEX')


def capture(out, side):
    keep = fighter_gait.ATTACKS
    if side == 'current':
        fighter_gait.ATTACKS = ()
    hashes, crops = [], {}
    wanted = {n * SECTION + t for n in range(len(NAMES)) for t in range(WINDOW[0], WINDOW[1], EVERY)}
    try:
        with launch() as (game, screen):
            def sink(tick, image, rows):
                hashes.append(digest(image))
                if tick in wanted:
                    me = next(r for r in rows if r['player'] == 0)
                    x0 = int(round(me['position'][0])) - CW // 2
                    y0 = int(round(me['ground'])) - CH + 20
                    crop = image[y0:y0 + CH, x0:x0 + CW].copy()
                    crop[..., 3] = 255
                    crops[tick] = crop
            play(game, screen, sink)
    finally:
        fighter_gait.ATTACKS = keep
    for n, name in enumerate(NAMES):
        ticks = sorted(t for t in crops if n * SECTION < t <= (n + 1) * SECTION)
        png(out / f'{side}_{name}.png', np.concatenate([crops[t] for t in ticks], axis=1))
    g0 = load(PS3 / 'g0' / 'reel' / 'reel.json')['frame_bgrx_sha256']
    same = sum(a == b for a, b in zip(hashes, g0, strict=True))
    info = dict(side=side, frames=len(hashes), equal_to_g0_reel_frames=same, window_local_ticks=WINDOW, every=EVERY)
    save(out / f'{side}_filmstrip.json', info)
    print('FILMSTRIP', info)


def compose(out):
    from art_surface import Surface, _dirty
    for name in NAMES:
        a, b = (pixels(out / f'{s}_{name}.png') for s in ('current', 'proposed'))
        h, w = a.shape[:2]
        c = Surface(w, 2 * h + 4)
        c.clear((40, 40, 40))
        c.flush()
        c.pixels[:h] = a
        c.pixels[h + 4:] = b
        c.pixels[..., 3] = 255
        _dirty(c.surface)
        for i, text in enumerate(('Current', 'Proposed')):
            c.color((0, 0, 0), .6)
            c.rect(4, i * (h + 4) + 4, 110, 24, True)
            c.color((255, 255, 255))
            c.text(10, i * (h + 4) + 22, f'{text} {name}', 14, True)
        for k in range(1, w // CW):
            c.color((255, 255, 255), .35)
            c.rect(k * CW, 0, 1, 2 * h + 4, True)
        png(out / f'stop_{name}.png', c)


if __name__ == '__main__':
    folder = setup(PS3 / sys.argv[2])
    if sys.argv[1] == 'compose':
        compose(folder)
    else:
        capture(folder, sys.argv[1])
