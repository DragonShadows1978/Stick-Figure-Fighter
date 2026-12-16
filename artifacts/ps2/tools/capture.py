"""Read the actual fighter painters, present the match and record scripted move passes."""
from contextlib import contextmanager
import json
import subprocess
import sys

import numpy as np

from runtime import BASE, ROOT, SIZE, TICKS, digest, launch, load, mode, png, save, setup
from game_engine import AttackType, FighterState, FOOT_OFFSET, GameLoop, Vector2, create_game
from match import Driver, PS1_MATCH
from sprite_system import CHARACTER_TO_PALETTE, LAST, Pose, SpriteSystem

JOINTS = ('pelvis', 'shoulderMid', 'lShoulder', 'rShoulder', 'lHip', 'rHip', 'neckEnd', 'headCenter',
          'lElbow', 'lWrist', 'rElbow', 'rWrist', 'lKnee', 'lAnkle', 'lToe', 'rKnee', 'rAnkle', 'rToe')
PAIRS = {tuple(pair) for pair in load(ROOT / 'artifacts/ps1/final/g2.json')['pairs']}
CHARACTERS = {v: k.name for k, v in CHARACTER_TO_PALETTE.items()}
DUOS = [('rush', 'zone'), ('pyre', 'ivy'), ('zone', 'rush'), ('ivy', 'pyre')]
STATES = {'idle': FighterState.IDLE, 'stance': FighterState.CROUCH, 'run': FighterState.WALKING,
          'jump': FighterState.JUMPING, 'block': FighterState.SHIELDING, 'hit': FighterState.HITSTUN}
STRIKES = {'jab': AttackType.JAB, 'hook': AttackType.FORWARD_TILT, 'uppercut': AttackType.UP_TILT,
           'kick': AttackType.DOWN_TILT, 'roundhouse': AttackType.SIDE_SPECIAL}
MOVES = ('idle', 'stance', 'run', 'jump', *STRIKES, 'block', 'hit')
assert len(PAIRS) == 44 and PAIRS == {(p, m) for p in CHARACTERS for m in MOVES}


# Prior art — SFF Full_Assets/rig.js draw order and PS1 Pose.draw (2026).
# PS2 indexes their live endpoints in a common, unreflected coordinate system.
def baked(pose):
    b = pose.lines
    return (b[5][0], b[5][1], *b[6], *b[7], b[13][1], pose.head, b[3][1], b[4][1],
            b[11][1], b[12][1], b[0][1], b[1][1], b[2][1], b[8][1], b[9][1], b[10][1])


def xy(points):
    return [[p.real, p.imag] for p in points]


# Prior art — SFF SpriteSystem (2026) timer and palette selection. PS2 taps only primary painter calls.
# No prior art known to me for this exact cross-renderer read-back.
@contextmanager
def observe(r):
    clock = SpriteSystem(preload=False)
    rig = mode(r) == 'rig'
    painter = type(r.rig) if rig else Pose
    original = painter.draw
    pending = []

    def read(instance, canvas, *args, **kwargs):
        if rig and not kwargs.get('is_afterimage', False):
            joints, x, y, right, palette, move = args[:6]
            points = tuple(joints[name] for name in JOINTS)
            pending.append((xy(points), x, y, right, palette, move))
        elif not rig and kwargs.get('outline', False):
            pending.append((xy(baked(instance)), *args[:3], None, None))
        return original(instance, canvas, *args, **kwargs)

    def collect(state, tick):
        assert len(pending) == len(state.fighters) == 2
        rows = []
        for f, (points, x, y, right, ink, track) in zip(state.fighters, pending):
            move = clock._resolve_state(f)[0]
            palette = clock._resolve_palette(f)
            assert right == f.facing_right
            assert not rig or (palette, move) == (ink, track)
            assert abs(x - f.position.x - r.shake_offset[0]) <= 3.000001
            rows.append(dict(tick=tick, player=f.player_id, state=f.state.name, state_frame=f.state_frame,
                             attack_frame=f.attack_frame, game_frame=state.frame, facing_right=right,
                             move=move, palette=palette, u=clock._phase(f, state.stage)/LAST,
                             anchor=[x, y], renderer=mode(r), points=points))
        pending.clear()
        return rows

    painter.draw = read
    try:
        yield collect
    finally:
        painter.draw = original


# Prior art — FFmpeg (Bellard et al., 2000), H.264 (ITU-T 2003), PS1 60 Hz game (2026).
# PS2 feeds the composed CPU front buffer. Unverified — lead to check "FFmpeg rawvideo x264 BT.709".
@contextmanager
def movie(path):
    if path is None:
        yield lambda frame: None
        return
    assert not path.exists()
    cmd = ['/usr/bin/ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-n',
           '-f', 'rawvideo', '-pixel_format', 'bgra', '-video_size', '1280x720', '-framerate', '60',
           '-i', 'pipe:0', '-an', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
           '-c:v', 'libx264', '-threads', '4', '-preset', 'fast', '-crf', '14', '-g', '120',
           '-color_primaries', 'bt709', '-colorspace', 'bt709', '-color_trc', 'bt709',
           '-movflags', '+faststart', str(path)]
    print('Encoder', cmd, flush=True)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        def send(frame):
            assert frame.shape == (SIZE[1], SIZE[0], 4) and frame.dtype == np.uint8
            enc.stdin.write(np.ascontiguousarray(frame))
        yield send
    if enc.returncode:
        raise subprocess.CalledProcessError(enc.returncode, cmd)


def match(out):
    with launch() as (game, screen):
        r = game.renderer
        driver = Driver(game.game_loop)
        driver.attach(game)
        flip = r.flip
        frames = []
        captures = out / 'match_frames'
        captures.mkdir()
        with (out / 'draws.jsonl').open('x') as data, observe(r) as collect, \
                movie(out / 'clip_match.mp4' if out != BASE else None) as send:

            def present():
                flip()
                tick = len(frames) + 1
                assert tick * 2 == len(driver.actions)
                image = screen.front(r)
                for row in collect(game.game_state, tick):
                    data.write(json.dumps(row, allow_nan=False, separators=(',', ':')) + '\n')
                frames.append(digest(image))
                if tick in (1, 546, 547, 548, 549, 1065, 2030, 3600) or tick % 600 == 0:
                    assert np.array_equal(image[..., :3], r.canvas.pixels[..., :3])
                    png(captures / f'{tick:04}.png', image)
                send(image)

            r.flip = present
            game.run(max_frames=TICKS)
        meta = dict(driver.record(), renderer=mode(r), transport=screen.kind, resolution=SIZE, fps=60,
                    frames=len(frames), fighter_frames=len(frames)*2, joints=JOINTS)
        print('MATCH', meta)
        save(out / 'match.json', dict(meta, frame_bgrx_sha256=frames))
        assert len(frames) == TICKS and meta['actions_sha256'] == PS1_MATCH['actions_sha256']


# Prior art — PS1 SpriteSystem attack clock, mapped states, game_engine gravity (SFF 2026).
# PS2 plays each character's full integer timer range and steps real jumps to contact.
def prepare_move(fighter, move, loop):
    f = fighter
    f.position = Vector2((448, 832)[f.player_id], loop.state.stage.main_platform.y - FOOT_OFFSET)
    if move in STRIKES:
        f.state = FighterState.SPECIAL if move == 'roundhouse' else FighterState.ATTACKING
        f.current_attack = f.get_attack_data(STRIKES[move]) or loop._get_attack_data(STRIKES[move])
        return f.current_attack.total_frames-1
    f.state = STATES[move]
    if move == 'jump':
        f.grounded = False
        f.velocity.y = -f.stats.jump_force
        return None
    from sprite_system import STATE_TO_MOVE
    return LAST * STATE_TO_MOVE[f.state][2]


def pairs(out):
    shots = out / 'pair_frames'
    shots.mkdir()
    samples = 0
    groups = []
    with launch() as (game, screen):
        r = game.renderer
        stage = None
        with observe(r) as collect, (out / 'pair_draws.jsonl').open('x') as data:
            for left, right in DUOS:
                for move in MOVES:
                    state = create_game('final_destination', CHARACTERS[left], CHARACTERS[right])
                    if stage is None:
                        stage = state.stage
                    state.stage = stage
                    game.game_state = game.game_loop.state = state
                    loop = GameLoop(state, headless=True)
                    last = [prepare_move(f, move, loop) for f in state.fighters]
                    r.knockback_trails.clear()
                    r.fighter_afterimages.clear()
                    r.effects.clear()
                    key = f'{left}_{right}_{move}'
                    for t in range(240):
                        if move == 'jump':
                            if t:
                                assert loop.step()
                            for i, f in enumerate(state.fighters):
                                if last[i] is None and f.grounded:
                                    last[i] = t
                        else:
                            state.frame = t
                            for i, f in enumerate(state.fighters):
                                f.state_frame = min(last[i], t)
                                if f.current_attack:
                                    f.attack_frame = f.state_frame
                        game._on_render(state)
                        shot = f'pair_frames/{key}_{t:03}.png'
                        image = screen.front(r)
                        png(out / shot, image)
                        for i, row in enumerate(collect(state, t)):
                            if last[i] is not None and t > last[i]:
                                continue
                            assert row['move'] == move and row['palette'] == (left, right)[i]
                            row.update(shot=shot)
                            data.write(json.dumps(row, allow_nan=False, separators=(',', ':')) + '\n')
                            samples += 1
                        if None not in last and t >= max(last):
                            break
                    else:
                        raise RuntimeError(key)
                    groups.append(dict(key=key, last_tick=last, frames=t+1))
                print('PAIRS', left, right, 'moves', len(MOVES), flush=True)
        meta = dict(transport=screen.kind, renderer=mode(r), resolution=SIZE, fps=60,
                    samples=samples, frames=sum(g['frames'] for g in groups), joints=JOINTS)
        save(out / 'pairs.json', dict(meta, pairs=sorted(PAIRS), groups=groups))
        print('PAIRS', len(PAIRS), meta)


if __name__ == '__main__':
    dict(pairs=pairs, match=match)[sys.argv[1]](setup(sys.argv[2]))
