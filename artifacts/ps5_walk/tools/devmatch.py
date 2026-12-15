"""Development reading of the seeded match without the display (the gate reading is gaitkit.py record)."""
import json
import sys

from stagekit import TICKS, save, setup
from fighter_animation import project
from fighter_art import FighterArt
from game_engine import GameLoop
from gaitkit import JOINTS, natural, w1, w2, w5
from match import Driver, fresh
from sprite_system import LAST, SpriteSystem, foot_line


def run(source, ticks=TICKS):
    sprites = SpriteSystem()
    art = FighterArt(sprites, source)
    loop = GameLoop(fresh(), headless=True)
    driver = Driver(loop)
    tracks = {0: [], 1: []}
    for tick in range(1, ticks + 1):
        state = driver.advance()
        for f in state.fighters:
            frame = art.sample(f, state.stage, state.hit_freeze_frames)
            actor = art.players[f.player_id]
            x = f.position.x + frame.plant + frame.shake[0]
            y = actor.floor + frame.shake[1]
            pts = project(frame.joints, frame.facing, x, y)
            tracks[f.player_id].append(dict(
                tick=tick, game_frame=state.frame, player=f.player_id, character=f.stats.character_type, state=f.state.name,
                grounded=f.grounded, ground=foot_line(f, state.stage) if f.grounded else None, facing=frame.facing,
                blend=frame.blend, frame_move=frame.move, move=sprites._resolve_state(f)[0],
                clock_phase=sprites._phase(f, state.stage) / LAST, attack=f.current_attack.attack_type.name
                if f.current_attack else None, joints={k: pts[k] for k in JOINTS}))
    return tracks


if __name__ == '__main__':
    out = setup(sys.argv[1])
    tracks = run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else TICKS)
    result = {}
    for p, track in tracks.items():
        bad, low = w1(track)
        r2 = w2(track)
        result[p] = dict(w1=len(bad), low=low, w2={k: v for k, v in r2.items()}, w5=w5(track))
        print(p, 'W1', len(bad), low, bad[:2])
        print(p, 'W2 drift', r2['max_drift_px'], 'over', r2['over_1px'], 'share', round(r2['planted_share'], 4),
              'unplanted', {k: round(v, 1) for k, v in r2['unplanted_by_state'].items()}, r2['worst'])
        print(p, 'W5', result[p]['w5']['checked'], result[p]['w5']['max_err'], result[p]['w5']['over'])
    save(out / 'devmatch.json', result)
