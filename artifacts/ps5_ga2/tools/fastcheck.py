"""PS5_G_A2 exploratory: headless reel and seeded match through FighterArt, read with PS5_I's readers (not a gate)."""
import json
import sys

from stagekit import TICKS
from gaitkit import w1, w2, w5
from reel import CHARACTERS, SCRIPT, command, section
from reelkit import events
from match import Driver, fresh
from fighter_animation import project
from fighter_art import FighterArt
from game_engine import GameLoop, InputState
from sprite_system import LAST, SpriteSystem, foot_line


def row(art, clock, f, state, tick, extra):
    frame = art.sample(f, state.stage, state.hit_freeze_frames)
    actor = art.players[f.player_id]
    pts = project(frame.joints, frame.facing, f.position.x + frame.plant + frame.shake[0], actor.floor + frame.shake[1])
    return dict(tick=tick, player=f.player_id, state=f.state.name, grounded=bool(f.grounded),
                ground=foot_line(f, state.stage) if f.grounded else None, position=[f.position.x, f.position.y],
                velocity=[f.velocity.x, f.velocity.y], move=clock._resolve_state(f)[0],
                clock_phase=clock._phase(f, state.stage) / LAST, frame_move=frame.move, phase=frame.phase,
                blend=frame.blend, facing=frame.facing, facing_right=f.facing_right, joints=pts,
                gait=gait_state(actor), **extra)


def gait_state(actor):
    feet = getattr(actor, 'feet', None)
    if not feet:
        return None
    return {s: (round(feet[s].x, 2), feet[s].planted, feet[s].kind, feet[s].age) for s in 'lr'}


def reel(sprites, characters=CHARACTERS):
    clock = SpriteSystem(preload=False)
    track = []
    tick = 0
    for character in characters:
        state = section(character)
        loop = GameLoop(state, headless=True)
        art = FighterArt(sprites)
        me, other = state.fighters
        first = True
        for ticks, label, name in SCRIPT:
            for i in range(ticks):
                command(me, name)
                other.input = InputState()
                if not first:
                    assert loop.step()
                first = False
                tick += 1
                r = row(art, clock, me, state, tick, dict(section=character, label=label, local=i))
                art.sample(other, state.stage, state.hit_freeze_frames)
                track.append(r)
    return track


def match(sprites):
    clock = SpriteSystem(preload=False)
    loop = GameLoop(fresh(), headless=True)
    driver = Driver(loop)
    art = FighterArt(sprites)
    tracks = {0: [], 1: []}
    for tick in range(1, TICKS + 1):
        s = driver.advance()
        for f in s.fighters:
            tracks[f.player_id].append(row(art, clock, f, s, tick, dict(game_frame=s.frame)))
    return tracks


def by_section(track):
    out = {}
    for i, r in enumerate(track):
        out.setdefault(r['section'], []).append(i)
    return out


def main(what):
    sprites = SpriteSystem()
    if what in ('reel', 'all'):
        track = reel(sprites)
        totals = {}
        for name, idx in by_section(track).items():
            ev = events(track, idx)
            seg = [track[i] for i in idx]
            for k in ('start', 'stop', 'turn'):
                t = totals.setdefault(k, [0, 0])
                t[0] += sum(e['passed'] for e in ev if e['kind'] == k)
                t[1] += sum(e['kind'] == k for e in ev)
            print(name, 'stops', [(e['label'], e['tick'], e['plant_offset']) for e in ev if e['kind'] == 'stop'],
                  'failed', [(e['kind'], e['label'], e['tick']) for e in ev if not e['passed']])
            ww = w2(seg)
            print(name, 'reel W2 drift', round(ww['max_drift_px'], 3), 'share', round(ww['planted_share'], 4),
                  'W1', len(w1(seg)[0]))
        print('REEL W4', totals)
        if len(sys.argv) > 2:
            with open(sys.argv[2], 'x') as dump:
                for r in track:
                    r = dict(r, joints={k: [v.real, v.imag] for k, v in r['joints'].items()})
                    dump.write(json.dumps(r) + '\n')
    if what in ('match', 'all'):
        tracks = match(sprites)
        for p, track in tracks.items():
            ww = w2(track)
            print('P%d' % (p + 1), 'W1', len(w1(track)[0]), 'W2 contacts', ww['contacts'], 'drift',
                  round(ww['max_drift_px'], 4), 'over1', ww['over_1px'], 'share', round(ww['planted_share'], 5),
                  'W5', {k: v for k, v in w5(track).items() if k != 'first'})


if __name__ == '__main__':
    main(sys.argv[1])
