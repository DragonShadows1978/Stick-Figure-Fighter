"""PS5_G scripted walk reel: each character walks, runs, starts, stops, turns and leaves a forward tilt."""
import json
import sys

from stagekit import BASE, ROOT, digest, launch, load, mode, png, save, setup
from gaitkit import observe
from game_engine import CONFIG, FighterState, InputState, create_game

CHARACTERS = ('RUSH', 'ZONE', 'GRAB', 'FLEX')
PARTNER = dict(RUSH='ZONE', ZONE='RUSH', GRAB='FLEX', FLEX='GRAB')
START_X, PARK_X = 260., 1040.

# (ticks, label, command); commands: idle, right, left, run_right, coast, tilt_left
SCRIPT = (
    (45, 'idle', 'idle'),
    (90, 'start_walk_right', 'right'),
    (45, 'stop', 'idle'),
    (70, 'turn_walk_left', 'left'),
    (40, 'stop', 'idle'),
    (40, 'walk_right', 'right'),
    (40, 'turn_in_walk_left', 'left'),
    (40, 'stop', 'idle'),
    (60, 'run_right', 'run_right'),
    (45, 'stop_from_run', 'coast'),
    (35, 'turn_walk_left', 'left'),
    (1, 'forward_tilt_from_walk', 'tilt_left'),
    (75, 'out_of_tilt', 'idle'),
    (30, 'idle', 'idle'),
)


def section(character):
    state = create_game('final_destination', character, PARTNER[character])
    me, other = state.fighters
    me.position.x, other.position.x = START_X, PARK_X
    me.facing_right, other.facing_right = True, False
    return state


def command(f, name):
    f.input = InputState()
    if name == 'right':
        f.input.right = True
    elif name == 'left':
        f.input.left = True
    elif name == 'tilt_left':
        f.input.left = True
        f.input.attack = True
    elif name == 'run_right':
        f.state = FighterState.RUNNING
        f.facing_right = True
        f.velocity.x = f.stats.run_speed / CONFIG.friction
    elif name == 'coast' and f.state == FighterState.RUNNING:
        f.state = FighterState.WALKING


def timeline():
    t = 0
    rows = []
    for ticks, label, name in SCRIPT:
        rows.append(dict(start=t, ticks=ticks, label=label, command=name))
        t += ticks
    return rows, t


def play(game, screen, sink, characters=CHARACTERS):
    r = game.renderer
    marks = []
    tick = 0
    with observe(r) as collect:
        for character in characters:
            state = section(character)
            game.game_state = game.game_loop.state = state
            loop = game.game_loop
            r.effects.clear()
            r.knockback_trails.clear()
            r.fighter_afterimages.clear()
            me, other = state.fighters
            marks.append(dict(character=character, start=tick))
            for ticks, label, name in SCRIPT:
                for i in range(ticks):
                    command(me, name)
                    other.input = InputState()
                    if not (tick == marks[-1]['start']):
                        assert loop.step()
                    game._on_render(state, present=False)
                    r.flip()
                    tick += 1
                    rows = collect(state, tick)
                    for row in rows:
                        row.update(section=character, label=label, command=name, local=i)
                    sink(tick, screen.front(r), rows)
    return marks, tick


def record(out, options):
    hashes = []
    with launch(**options) as (game, screen), (out / 'reel_joints.jsonl').open('x') as data:
        shots = out / 'reel_stills'
        shots.mkdir(exist_ok=True)

        def sink(tick, image, rows):
            hashes.append(digest(image))
            for row in rows:
                data.write(json.dumps(row, allow_nan=False, separators=(',', ':')) + '\n')
            if tick % 40 == 0:
                png(shots / f'{tick:04}.png', image)

        marks, ticks = play(game, screen, sink)
        meta = dict(renderer=mode(game.renderer), transport=screen.kind, ticks=ticks, sections=marks,
                    script=timeline()[0], pose_source=type(next(iter(game.renderer.rig.players.values()))).__name__)
    save(out / 'reel.json', dict(meta, frame_bgrx_sha256=hashes))
    print('REEL', {k: v for k, v in meta.items() if k != 'script'})
    return meta


if __name__ == '__main__':
    folder = setup(sys.argv[1])
    record(folder, json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
