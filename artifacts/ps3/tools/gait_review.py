"""Supplementary sustained gait checks for the game renderer."""
from math import ceil
import sys

import numpy as np

from stagekit import save, setup
from fighter_animation import FEET, STRIDE
from fighter_art import FighterArt
from game_engine import FighterState, GameLoop, create_game
from sprite_system import SCALE, CHARACTER_TO_PALETTE, SpriteSystem


# Prior art — SFF PS3 M5 (2026), Kovar et al. (2002) stance contacts.
# PS3 compares support and forward progression over repeated steps. Unverified — lead to check "footskate cleanup".
def track(art, name, status, direction):
    game = create_game('final_destination', name, 'ZONE')
    loop = GameLoop(game,headless=True)
    f = game.fighters[0]
    f.state = status
    f.facing_right = direction > 0
    f.position.x = 500 if f.facing_right else 780
    f.position.y = game.stage.main_platform.y - 40.
    f.velocity.x = direction*(f.stats.run_speed if status == FighterState.RUNNING else f.stats.walk_speed)
    frames = []
    for t in range(ceil(4*STRIDE/abs(f.velocity.x))+1):
        if t:
            loop._apply_physics(f)
            f.state_frame += 1
        frame = art.sample(f,game.stage,0)
        support = max(FEET, key=lambda k: frame.joints[k].imag)
        x = f.position.x + frame.plant
        ankle = x + SCALE * frame.facing * frame.joints[support].real
        frames.append(dict(tick=t, phase=frame.phase, stance=support, foot=ankle, root=x, offset=frame.plant))
    velocity = np.diff([r['root'] for r in frames])*direction
    slips = [abs(r['foot']-s['foot']) for r,s in zip(frames,frames[1:]) if r['stance']==s['stance']]
    return dict(character=name,state=status.name,direction=direction,speed=f.velocity.x,frames=frames,
                same_support=len(slips),mean_slip_px=float(np.mean(slips)),max_slip_px=max(slips),
                min_advance_px=float(velocity.min()),max_advance_px=float(velocity.max()),
                backward=int((velocity < -1e-9).sum()),max_accel=float(abs(np.diff(velocity)).max()))


if __name__ == '__main__':
    out = setup(sys.argv[1])
    art = FighterArt(SpriteSystem())
    cases = [track(art,k.name,status,d) for k in CHARACTER_TO_PALETTE
             for status in (FighterState.WALKING,FighterState.RUNNING) for d in (1,-1)]
    for r in cases[::2]:
        print(r['character'], r['state'], 'slip mean/max', r['mean_slip_px'], r['max_slip_px'],
              'advance min/max', r['min_advance_px'], r['max_advance_px'], 'backward',r['backward'])
    print('backward',sum(r['backward'] for r in cases), 'max acceleration',max(r['max_accel'] for r in cases))
    save(out/'gait.json',cases)
