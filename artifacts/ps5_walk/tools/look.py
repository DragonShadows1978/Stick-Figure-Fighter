"""Development viewer: scripted reel section rendered headless into PNG strips plus quick readings."""
import json
import sys

import numpy as np

from stagekit import png, setup
from art_surface import Surface
from fighter_animation import project
from fighter_art import FighterArt
from game_engine import GameLoop
from gaitkit import JOINTS, w1, w2
from reel import SCRIPT, command, section
from sprite_system import SpriteSystem, foot_line

W, H = 230, 190


def run(character, source, labels=None):
    sprites = SpriteSystem()
    art = FighterArt(sprites, source)
    state = section(character)
    loop = GameLoop(state, headless=True)
    me = state.fighters[0]
    rows, shots = [], []
    tick = 0
    for ticks, label, name in SCRIPT:
        for i in range(ticks):
            command(me, name)
            if tick:
                assert loop.step()
            tick += 1
            frame = art.sample(me, state.stage, state.hit_freeze_frames)
            actor = art.players[me.player_id]
            x = me.position.x + frame.plant + frame.shake[0]
            y = actor.floor + frame.shake[1]
            pts = project(frame.joints, frame.facing, x, y)
            rows.append(dict(tick=tick, player=0, character=character, state=me.state.name,
                             grounded=me.grounded, ground=foot_line(me, state.stage) if me.grounded else None,
                             facing=frame.facing, facing_right=me.facing_right, blend=frame.blend,
                             frame_move=frame.move, move=frame.move, clock_phase=frame.phase, label=label,
                             local=i, section=character, position=[me.position.x, me.position.y],
                             joints={k: pts[k] for k in JOINTS}))
            if labels is None or label in labels:
                shots.append((tick, label, frame, x, y, me.position.x, foot_line(me, state.stage)))
    return art, rows, shots


def strip(art, shots, path, every=1, columns=12):
    picks = shots[::every]
    rows = (len(picks) + columns - 1) // columns
    sheet = np.zeros((rows * H, columns * W, 4), np.uint8)
    for n, (tick, label, frame, x, y, cx, ground) in enumerate(picks):
        c = Surface(W, H)
        c.clear((24, 24, 34))
        ox, oy = cx - W / 2, ground - H + 22
        c.color((70, 70, 90))
        c.rect(0, ground - oy, W, 2, True)
        for gx in range(int(ox // 20) * 20, int(ox + W) + 20, 20):
            c.rect(gx - ox, ground - oy, 1, 6, True)
        art.draw(c, frame, x - ox, y - oy, floor=ground - oy, camera=(0, 0))
        c.color((200, 200, 200))
        c.text(4, 12, f'{tick} {label[:18]}', 10)
        c.flush()
        r, k = divmod(n, columns)
        sheet[r*H:(r+1)*H, k*W:(k+1)*W] = c.pixels
    png(path, sheet)
    if columns == 4:
        big = sheet.repeat(2, 0).repeat(2, 1)
        for n in range(0, rows, 2):
            png(path.with_name(f'{path.stem}_x2_{n // 2:02}.png'), np.ascontiguousarray(big[n*2*H:(n+2)*2*H]))


if __name__ == '__main__':
    out = setup(sys.argv[1])
    character, source = sys.argv[2], sys.argv[3]
    labels = sys.argv[4].split(',') if len(sys.argv) > 4 and sys.argv[4] != 'all' else None
    every = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    art, rows, shots = run(character, source, labels)
    tag = f'{character}_{source}_{sys.argv[4] if len(sys.argv) > 4 else "all"}_{every}'.replace(',', '+')
    strip(art, shots, out / f'{tag}.png', every, int(sys.argv[6]) if len(sys.argv) > 6 else 12)
    import reelkit
    with (out / f'{tag}.jsonl').open('w') as dump:
        for r in rows:
            dump.write(json.dumps(dict(r, joints={k: [v.real, v.imag] for k, v in r['joints'].items()})) + '\n')
    res = reelkit.summarize(out / f'{tag}.jsonl')
    for k in ('walk', 'run'):
        print(k, {a: (round(b, 2) if isinstance(b, float) else b) for a, b in res['w3'][character][k].items()})
    print('lean', res['w3'][character]['lean_vs_accel'])
    print('W4', [(e['kind'], e['tick'], e['passed'], {a: b for a, b in e.items() if a not in ('kind', 'tick', 'passed', 'label')}) for e in res['w4'][character]])
    for r in rows:
        r['joints'] = {k: complex(v) for k, v in r['joints'].items()}
    bad, low = w1(rows)
    print('W1', len(bad), low, bad[:3])
    print('W2', json.dumps({k: v for k, v in w2(rows).items() if k != 'worst'}), w2(rows)['worst'])
