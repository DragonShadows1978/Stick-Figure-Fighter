"""W7 clips: each side recorded from its own game on :2 to a lossless intermediate, then composed side by side."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from stagekit import GAME, PS3, SIDE, SIZE, TICKS, digest, launch, load, save, setup
from match import Driver
from reel import CHARACTERS, SCRIPT, command, section
from game_engine import InputState
from sprite_system import foot_line

W, H = SIZE
LABELS = ('Current', 'Proposed')
SIDES = ('current', 'proposed')
TMP = Path('/tmp/ps5ga2')
PART = (H, W // 2, 4)


# Prior art: FFmpeg (Bellard et al. 2000) rawvideo to H.264 (ITU-T 2003) and FFV1 (Niedermayer 2003, RFC 9043)
# as a lossless intermediate. Unverified, lead to check "FFmpeg rawvideo libx264", "FFV1 RFC 9043".
class Encoder:
    def __init__(self, path, lossless=False):
        assert not path.exists()
        size = f'{PART[1]}x{PART[0]}' if lossless else f'{W}x{H}'
        codec = ['-c:v', 'ffv1', '-level', '3', '-pix_fmt', 'bgra'] if lossless else [
            '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
            '-c:v', 'libx264', '-threads', '4', '-preset', 'fast', '-crf', '16', '-g', '120',
            '-color_primaries', 'bt709', '-colorspace', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart']
        self.cmd = ['/usr/bin/ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-n',
                    '-f', 'rawvideo', '-pixel_format', 'bgra', '-video_size', size, '-framerate', '60',
                    '-i', 'pipe:0', '-an', *codec, str(path)]
        self.proc = subprocess.Popen(self.cmd, stdin=subprocess.PIPE)
        self.frames = 0

    def send(self, frame):
        assert frame.dtype == np.uint8
        self.proc.stdin.write(np.ascontiguousarray(frame))
        self.frames += 1

    def close(self):
        self.proc.stdin.close()
        if self.proc.wait():
            raise subprocess.CalledProcessError(self.proc.returncode, self.cmd)


def frames(path):
    cmd = ['/usr/bin/ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-i', str(path),
           '-f', 'rawvideo', '-pix_fmt', 'bgra', 'pipe:1']
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = PART[0] * PART[1] * 4
    while True:
        buf = proc.stdout.read(n)
        if not buf:
            break
        assert len(buf) == n
        yield np.frombuffer(buf, np.uint8).reshape(PART)
    if proc.wait():
        raise subprocess.CalledProcessError(proc.returncode, cmd)


def half(frame):
    f = frame[..., :3].astype(np.uint16)
    small = (f[0::2, 0::2] + f[1::2, 0::2] + f[0::2, 1::2] + f[1::2, 1::2] + 2) >> 2
    out = np.zeros(PART, np.uint8)
    out[H//4:H//4 + H//2, :, :3] = small
    out[..., 3] = 255
    return out


def crop(frame, cx, ground):
    x0 = int(round(min(max(cx - W//8, 0), W - W//4)))
    y0 = int(round(min(max(ground - 300, 0), H - H//2)))
    region = frame[y0:y0 + H//2, x0:x0 + W//4].copy()
    region[..., 3] = 255
    return region.repeat(2, 0).repeat(2, 1)


def side_match(out):
    full, sent = [], []
    enc = Encoder(TMP / f'{SIDE}_match.mkv', lossless=True)
    with launch() as (game, screen):
        driver = Driver(game.game_loop)
        driver.attach(game)
        for _ in range(TICKS):
            game._match_tick()
            image = screen.front(game.renderer)
            full.append(digest(image))
            part = half(image)
            sent.append(digest(part))
            enc.send(part)
        enc.close()
        meta = dict(driver.record(), transport=screen.kind,
                    pose_source=type(next(iter(game.renderer.rig.players.values()))).__name__)
    base = load(PS3 / SIDE / 'match' / 'match.json')
    assert meta['actions_sha256'] == base['actions_sha256']
    same = sum(a == b for a, b in zip(full, base['frame_bgrx_sha256'], strict=True))
    info = dict(side=SIDE, game=str(GAME), task='match', frames=enc.frames, actions=meta,
                equal_to_side_match_record=same, intermediate=str(TMP / f'{SIDE}_match.mkv'))
    print('SIDE MATCH', {k: v for k, v in info.items() if k != 'actions'}, flush=True)
    return info, dict(full=full, sent=sent, captions=[None] * len(sent))


def side_reel(out):
    full, sent, captions, timeline = [], [], [], []
    enc = Encoder(TMP / f'{SIDE}_reel.mkv', lossless=True)
    with launch() as (game, screen):
        r = game.renderer
        for character in CHARACTERS:
            state = section(character)
            game.game_state = game.game_loop.state = state
            r.effects.clear()
            r.knockback_trails.clear()
            r.fighter_afterimages.clear()
            me, other = state.fighters
            first = True
            for ticks, label_, name in SCRIPT:
                timeline.append(dict(character=character, label=label_, start_frame=enc.frames, ticks=ticks))
                for _ in range(ticks):
                    command(me, name)
                    other.input = InputState()
                    if not first:
                        assert game.game_loop.step()
                    first = False
                    game._on_render(state, present=False)
                    r.flip()
                    image = screen.front(r)
                    full.append(digest(image))
                    part = crop(image, me.position.x, foot_line(me, state.stage))
                    sent.append(digest(part))
                    captions.append(f'{character}  {label_.replace("_", " ")}')
                    enc.send(part)
        enc.close()
        pose = type(next(iter(r.rig.players.values()))).__name__
    ref = PS3 / SIDE / 'reel' / 'reel.json'
    same = None
    if ref.exists():
        same = sum(a == b for a, b in zip(full, load(ref)['frame_bgrx_sha256'], strict=True))
    info = dict(side=SIDE, game=str(GAME), task='reel', frames=enc.frames, pose_source=pose, transport=screen.kind,
                equal_to_side_reel_record=same, timeline=timeline, intermediate=str(TMP / f'{SIDE}_reel.mkv'),
                crop='320x360 game pixels around the side\'s own fighter, doubled to 640x720')
    print('SIDE REEL', {k: v for k, v in info.items() if k != 'timeline'}, flush=True)
    return info, dict(full=full, sent=sent, captions=captions)


def label(canvas, caption=None):
    for i, text in enumerate(LABELS):
        canvas.color((0, 0, 0), .55)
        canvas.rect(i*W//2 + 12, 10, 150, 40, True)
        canvas.color((255, 255, 255))
        canvas.text(i*W//2 + 24, 40, text, 26, True)
    if caption:
        canvas.color((0, 0, 0), .55)
        canvas.rect(W//2 - 170, H - 40, 340, 30, True)
        canvas.color((230, 230, 230))
        canvas.text(W//2, H - 18, caption, 16, False, 1)
    canvas.color((255, 255, 255), .8)
    canvas.rect(W//2 - 1, 0, 2, H, True)


def compose(left, right, caption=None):
    from art_surface import Surface, _dirty
    c = Surface(W, H)
    c.clear((0, 0, 0))
    c.flush()
    for i, img in enumerate((left, right)):
        c.pixels[:, i*W//2:(i+1)*W//2] = img
    c.pixels[..., 3] = 255
    _dirty(c.surface)
    label(c, caption)
    c.flush()
    return c.pixels.copy()


def compose_clips(out, task):
    assert SIDE == 'proposed'
    sides = [load(out / f'{s}_{task}_side.json') for s in SIDES]
    hashes = [s['hashes']['sent'] for s in sides]
    captions = sides[0]['hashes']['captions']
    assert captions == sides[1]['hashes']['captions'] and len(hashes[0]) == len(hashes[1])
    names = dict(match=('match_seed20261213.mp4',), reel=('walk_reel.mp4', 'walk_reel_quarter.mp4'))[task]
    clips = PS3 / 'clips'
    clips.mkdir(exist_ok=True)
    encs = [Encoder(clips / n) for n in names]
    checked = 0
    for n, (a, b) in enumerate(zip(*(frames(TMP / f'{s}_{task}.mkv') for s in SIDES), strict=True)):
        assert digest(a) == hashes[0][n] and digest(b) == hashes[1][n], n
        checked += 1
        frame = compose(a, b, captions[n])
        encs[0].send(frame)
        if len(encs) > 1:
            for _ in range(4):
                encs[1].send(frame)
    for e in encs:
        e.close()
    info = dict(task=task, paths=list(names), frames=[e.frames for e in encs], decoded_frames_hash_checked=checked,
                labels=LABELS, sides={s: {k: v for k, v in d.items() if k != 'hashes'} for s, d in zip(SIDES, sides)})
    print('COMPOSED', {k: v for k, v in info.items() if k != 'sides'}, flush=True)
    return info


if __name__ == '__main__':
    mode, task = sys.argv[1:3]
    folder = setup(PS3 / 'clips_work')
    if mode == 'side':
        info, hashes = (side_match if task == 'match' else side_reel)(folder)
        save(folder / f'{SIDE}_{task}_side.json', dict(info, hashes=hashes))
    else:
        save(folder / f'{task}_compose.json', compose_clips(folder, task))
