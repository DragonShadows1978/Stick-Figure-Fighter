"""Development viewer: seeded-match frames of one fighter rendered headless into PNG strips."""
import sys

from stagekit import setup
from fighter_art import FighterArt
from game_engine import GameLoop
from look import strip
from match import Driver, fresh
from sprite_system import SpriteSystem, foot_line

if __name__ == '__main__':
    out = setup(sys.argv[1])
    player, lo, hi, source = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    every = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    art = FighterArt(SpriteSystem(), source)
    driver = Driver(GameLoop(fresh(), headless=True))
    shots = []
    for tick in range(1, hi + 1):
        state = driver.advance()
        for f in state.fighters:
            frame = art.sample(f, state.stage, state.hit_freeze_frames)
            if f.player_id == player and tick >= lo:
                actor = art.players[player]
                label = f.current_attack.attack_type.name if f.current_attack else f.state.name
                shots.append((tick, label, frame, f.position.x + frame.plant + frame.shake[0],
                              actor.floor + frame.shake[1], f.position.x, foot_line(f, state.stage)))
    strip(art, shots, out / f'match_p{player}_{lo}_{hi}_{source}.png', every, 4)
