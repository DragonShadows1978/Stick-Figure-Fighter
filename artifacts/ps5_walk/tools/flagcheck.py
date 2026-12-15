"""FLAGS: run the real CLI parser for each renderer flag on the seeded match and compare presents."""
import random
import sys
import time

import numpy as np
from unittest.mock import patch

from stagekit import BASE, SEED, digest, display, load, main, mode, png, save, setup
from match import Driver

FRAMES = 600
SETTLE_S = 3


def check(out, option, reference):
    args = ['main.py', '--display', ':2', '--quick', '--p1', 'RUSH', '--p2', 'ZONE', '--stage', 'battlefield',
            '--max-frames', str(FRAMES)] + ([option] if option else [])
    entry = main.StickFighterGame
    run = entry.run
    hashes, meta = [], {}

    def seeded(game, max_frames):
        game.mode = main.GameMode.MATCH
        r = game.renderer
        driver = Driver(game.game_loop)
        driver.attach(game)
        flip = r.flip

        def present():
            flip()
            image = screen.front(r)
            hashes.append(digest(image))
            if len(hashes) == 300:
                png(out / f'flag_{option.strip("-") or "default"}.png', image)

        r.flip = present
        result = run(game, max_frames)
        actors = getattr(r.rig, 'players', {}) if r.rig else {}
        meta.update(mode=mode(r), pose_source=type(next(iter(actors.values()))).__name__ if actors else None,
                    actions_sha256_prefix=digest(driver.actions))
        return result

    time.sleep(SETTLE_S)
    random.seed(SEED)
    np.random.seed(SEED)
    with display() as screen, patch.object(entry, 'run', seeded), patch.object(sys, 'argv', args):
        main.main()
    row = dict(option=option or '(default)', argv=args, frames=len(hashes), **meta)
    if reference is not None:
        row['reference'] = reference[0]
        row['equal_to_reference'] = sum(a == b for a, b in zip(hashes, reference[1][:FRAMES]))
    print('FLAG', row, flush=True)
    return dict(row, frame_bgrx_sha256=hashes)


if __name__ == '__main__':
    out = setup(sys.argv[1])
    final = sys.argv[2]
    rows = [check(out, '', ('final match', load(setup(final) / 'match.json')['frame_bgrx_sha256'])),
            check(out, '--ps3-animator', ('baseline match', load(BASE / 'match.json')['frame_bgrx_sha256'])),
            check(out, '--sprites', None), check(out, '--procedural', None)]
    save(out / 'flags.json', rows)
