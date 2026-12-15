"""W7 clips: Current (PS3 Animator, the 2ac8a88 default) and Proposed (gait) side by side, from the game on :2."""
from contextlib import ExitStack
import ctypes
import subprocess
import sys

import numpy as np

from stagekit import BASE, SIZE, TICKS, digest, display, load, save, setup
from art_surface import Surface, _dirty
import main
from game_engine import CONFIG, InputState
from match import Driver
from reel import CHARACTERS, SCRIPT, command, section
from sprite_system import foot_line

W, H = SIZE
LABELS = ('Current', 'Proposed')


def show(screen, g):
    lib = screen.lib
    lib.XRaiseWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    lib.XRaiseWindow(g.renderer.display, g.renderer.window)
    screen.sync(g.renderer)


def game(screen, source):
    g = main.StickFighterGame(display_name=':2', skip_menus=True, p1_character='RUSH', p2_character='ZONE',
                              stage_name='battlefield', pose_source=source)
    g.mode = main.GameMode.MATCH
    assert (g.renderer.width, g.renderer.height) == SIZE and CONFIG.target_fps == 60
    return g


# Prior art: FFmpeg (Bellard et al. 2000) rawvideo to H.264 (ITU-T 2003), as PS3 capture.movie.
# Unverified, lead to check "FFmpeg rawvideo libx264".
class Encoder:
    def __init__(self, path):
        assert not path.exists()
        self.cmd = ['/usr/bin/ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-n',
                    '-f', 'rawvideo', '-pixel_format', 'bgra', '-video_size', f'{W}x{H}', '-framerate', '60',
                    '-i', 'pipe:0', '-an', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
                    '-c:v', 'libx264', '-threads', '4', '-preset', 'fast', '-crf', '16', '-g', '120',
                    '-color_primaries', 'bt709', '-colorspace', 'bt709', '-color_trc', 'bt709',
                    '-movflags', '+faststart', str(path)]
        self.proc = subprocess.Popen(self.cmd, stdin=subprocess.PIPE)
        self.frames = 0

    def send(self, frame):
        assert frame.shape == (H, W, 4) and frame.dtype == np.uint8
        self.proc.stdin.write(np.ascontiguousarray(frame))
        self.frames += 1

    def close(self):
        self.proc.stdin.close()
        if self.proc.wait():
            raise subprocess.CalledProcessError(self.proc.returncode, self.cmd)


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


def half(frame):
    f = frame[..., :3].astype(np.uint16)
    small = (f[0::2, 0::2] + f[1::2, 0::2] + f[0::2, 1::2] + f[1::2, 1::2] + 2) >> 2
    out = np.zeros((H, W//2, 4), np.uint8)
    out[H//4:H//4 + H//2, :, :3] = small
    out[..., 3] = 255
    return out


def crop(frame, cx, ground):
    x0 = int(round(min(max(cx - W//8, 0), W - W//4)))
    y0 = int(round(min(max(ground - 300, 0), H - H//2)))
    region = frame[y0:y0 + H//2, x0:x0 + W//4]
    return region.repeat(2, 0).repeat(2, 1)


def match_clip(out):
    hashes = {k: [] for k in LABELS}
    with display() as screen, ExitStack() as stack:
        games = [game(screen, s) for s in ('animator', 'gait')]
        for g in games:
            stack.callback(g.cleanup)
        drivers = [Driver(g.game_loop) for g in games]
        for g, d in zip(games, drivers):
            d.attach(g)
        enc = Encoder(out / 'match_seed20261213.mp4')
        rng = [np.random.get_state()] * 2
        for tick in range(TICKS):
            frames = []
            for i, (g, d, name) in enumerate(zip(games, drivers, LABELS)):
                np.random.set_state(rng[i])
                show(screen, g)
                g._match_tick()
                rng[i] = np.random.get_state()
                image = screen.front(g.renderer)
                hashes[name].append(digest(image))
                frames.append(half(image))
            enc.send(compose(*frames))
        enc.close()
        record = [d.record() for d in drivers]
    assert record[0]['actions_sha256'] == record[1]['actions_sha256'] == load(BASE / 'match.json')['actions_sha256']
    base = load(BASE / 'match.json')['frame_bgrx_sha256']
    same = sum(a == b for a, b in zip(hashes['Current'], base, strict=True))
    info = dict(path='match_seed20261213.mp4', frames=enc.frames, actions=record[0], current_equal_to_baseline=same,
                transport=screen.kind)
    print('MATCH CLIP', {k: v for k, v in info.items() if k != 'actions'}, flush=True)
    return info, hashes


def reel_clip(out):
    hashes = {k: [] for k in LABELS}
    with display() as screen, ExitStack() as stack:
        games = [game(screen, s) for s in ('animator', 'gait')]
        for g in games:
            stack.callback(g.cleanup)
        normal = Encoder(out / 'walk_reel.mp4')
        quarter = Encoder(out / 'walk_reel_quarter.mp4')
        timeline = []
        rng = [np.random.get_state()] * 2
        for character in CHARACTERS:
            states = [section(character) for _ in games]
            for g, s in zip(games, states):
                g.game_state = g.game_loop.state = s
                g.renderer.effects.clear()
                g.renderer.knockback_trails.clear()
                g.renderer.fighter_afterimages.clear()
            first = True
            for ticks, label_, name in SCRIPT:
                timeline.append(dict(character=character, label=label_, start_frame=normal.frames, ticks=ticks))
                for _ in range(ticks):
                    images = []
                    for i, (g, s) in enumerate(zip(games, states)):
                        np.random.set_state(rng[i])
                        me, other = s.fighters
                        command(me, name)
                        other.input = InputState()
                        if not first:
                            assert g.game_loop.step()
                        show(screen, g)
                        g._on_render(s, present=False)
                        g.renderer.flip()
                        rng[i] = np.random.get_state()
                        images.append(screen.front(g.renderer))
                    first = False
                    for n, img in zip(LABELS, images):
                        hashes[n].append(digest(img))
                    me0, me1 = states[0].fighters[0], states[1].fighters[0]
                    assert me0.position.to_tuple() == me1.position.to_tuple() and me0.state == me1.state
                    ground = foot_line(me0, states[0].stage)
                    caption = f'{character}  {label_.replace("_", " ")}'
                    frame = compose(*(crop(img, me0.position.x, ground) for img in images), caption)
                    normal.send(frame)
                    for _ in range(4):
                        quarter.send(frame)
        normal.close()
        quarter.close()
    base = load(BASE / 'reel_v2' / 'reel.json')['frame_bgrx_sha256']
    same = sum(a == b for a, b in zip(hashes['Current'], base, strict=True))
    info = dict(paths=['walk_reel.mp4', 'walk_reel_quarter.mp4'], frames=normal.frames, quarter_frames=quarter.frames,
                current_equal_to_baseline=same, transport=screen.kind, timeline=timeline,
                crop='320x360 game pixels around the fighter, doubled to 640x720 per side')
    print('REEL CLIP', {k: v for k, v in info.items() if k != 'timeline'}, flush=True)
    return info, hashes


if __name__ == '__main__':
    folder = setup(sys.argv[1])
    task = sys.argv[2]
    info, hashes = (match_clip if task == 'match' else reel_clip)(folder)
    save(folder / f'{task}_clip.json', dict(info, frame_bgrx_sha256=hashes))
