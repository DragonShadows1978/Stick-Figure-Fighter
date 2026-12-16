"""PS4 default-game capture and CPU video verification."""
from contextlib import contextmanager
import ctypes as ct
import json
import os
import subprocess
import sys

import numpy as np

from common import ROSTER, SEEDS, SIZE, TICKS, digest, folder, load, save
from match import Driver, ge, seed_all, sources
from readings import read_rows
import input_system
import main
import renderer
from game_engine import CONFIG


# Prior art — SFF PS3 stagekit (2026). PS4 retains both transports for the same seeded run.
# Prior art — MIT X11 (1987) XPutImage, XCopyArea and XGetImage. PS3 maps the two copies onto CPU arrays.
# Unverified — lead to check "Xlib XCopyArea XPutImage XGetImage XSync".
# SFF PS2 runtime (2026) array backend. PS3 also validates the present count.
class Arrays:
    def __init__(self):
        self.front = np.empty((SIZE[1], SIZE[0], 4), dtype='u1')
        self.back = np.empty_like(self.front)
        self.keys = {}
        self.presents = 0

    def XOpenDisplay(self, name):
        assert name == b':2'
        return 1

    def XKeysymToKeycode(self, d, key):
        return self.keys.setdefault(key, len(self.keys) + 8)

    def XQueryKeymap(self, d, target):
        ct.memset(target, 0, 32)
        return 1

    def XCreateImage(self, d, visual, depth, fmt, start, addr, w, h, pad, stride):
        assert (w, h) == SIZE and stride == w * 4
        return np.ctypeslib.as_array((ct.c_uint8 * (h * stride)).from_address(addr)).reshape(h, w, 4),

    def XPutImage(self, d, buf, gc, pixels, sx, sy, x, y, w, h):
        assert buf == 4 and (sx, sy, x, y, w, h) == (0, 0, 0, 0, *SIZE)
        np.copyto(self.back, pixels[0])

    def XCopyArea(self, d, buf, win, gc, sx, sy, w, h, x, y):
        assert (buf, win) == (4, 3) and (sx, sy, x, y, w, h) == (0, 0, 0, 0, *SIZE)
        np.copyto(self.front, self.back)
        self.presents += 1

    def __getattr__(self, method):
        values = dict(XCreateSimpleWindow=3, XCreatePixmap=4, XDefaultDepth=24, XWhitePixel=0xffffff,
                      XPending=0, XBlackPixel=0, XDefaultScreen=0)
        if method in values:
            return lambda *args: values[method]
        if method in ('XRootWindow', 'XDefaultColormap', 'XCreateGC', 'XDefaultVisual', 'XInternAtom',
                      'XStoreName', 'XSetWMProtocols', 'XSelectInput', 'XSetLineAttributes', 'XMapWindow',
                      'XFlush', 'XFree', 'XFreePixmap', 'XFreeGC', 'XDestroyWindow', 'XCloseDisplay'):
            return lambda *args: 1
        raise AttributeError(method)


class Output:
    def __init__(self):
        x = renderer._x11
        d = x.XOpenDisplay(b':2')
        if d:
            x.XCloseDisplay(d)
            x.XSync.argtypes = [ct.c_void_p, ct.c_int]
            x.XSync.restype = ct.c_int
            self.kind = 'X11 :2'
        else:
            self.kind = 'offscreen'
            renderer._x11 = input_system._x11 = Arrays()
        self.lib = renderer._x11
        print('Display', self.kind)

    def sync(self, r):
        if self.kind != 'offscreen':
            self.lib.XSync(r.display, 0)

    def front(self, r):
        if self.kind == 'offscreen':
            return self.lib.front
        self.sync(r)
        data = self.lib.XGetImage(r.display, r.window, 0, 0, *SIZE, 0xffffffff, 2)
        if not data:
            raise RuntimeError('XGetImage failed on :2')
        try:
            meta = renderer._XImageHeader.from_address(data)
            assert meta.bits_per_pixel == 32 and meta.byte_order == 0
            buf = ct.string_at(meta.data, r.height * meta.bytes_per_line)
            return np.frombuffer(buf, dtype='u1').reshape(r.height, -1)[:, :4*r.width].reshape(r.height, r.width, 4)
        finally:
            self.lib.XDestroyImage(data)


@contextmanager
def display():
    assert os.environ['DISPLAY'] == ':2'
    prev = renderer._x11, input_system._x11
    try:
        yield Output()
    finally:
        renderer._x11, input_system._x11 = prev


@contextmanager
def launch(**options):
    with display() as screen:
        game = main.StickFighterGame(display_name=':2', skip_menus=True, p1_character=ROSTER[0],
                                     p2_character=ROSTER[1], stage_name='battlefield', **options)
        try:
            game.mode = main.GameMode.MATCH
            assert (game.renderer.width, game.renderer.height) == SIZE and CONFIG.target_fps == 60
            yield game, screen
        finally:
            game.cleanup()


def mode(r):
    if getattr(r, 'rig', None) is not None:
        return 'rig'
    return 'sprites' if r.use_sprites else 'procedural'


# Prior art — SFF PS3 capture.movie (2026). PS4 binds each present to a recorded simulation tick.
# Prior art — FFmpeg (Bellard et al., 2000), H.264 (ITU-T 2003), PS1 60 Hz game (2026).
# PS3 feeds the composed CPU front buffer. Unverified — lead to check "FFmpeg rawvideo x264 BT.709".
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


def capture(out, traces):
    seed_all(SEEDS[0])
    target = load(traces / 'runs.json')['runs'][0]
    assert target['seed'] == SEEDS[0] and not target['forced_start']
    expected = read_rows(traces / 'traces' / f'{SEEDS[0]}.jsonl', target['file_sha256'])
    mp4 = out / 'clip_match.mp4'
    frames = []
    with launch() as (game, screen):
        r = game.renderer
        assert mode(r) == 'rig'
        driver = Driver(game.game_loop, SEEDS[0])
        driver.attach(game)
        flip = r.flip
        with movie(mp4) as send:
            def present():
                flip()
                index = len(frames)
                row = expected[index]
                assert row['tick'] == index + 1 and len(driver.actions) == (index + 1) * 2
                state = game.game_state
                assert state.frame == row['frame'] and state.hit_freeze_frames == row['freeze']
                for f, record in zip(state.fighters, row['fighters'], strict=True):
                    assert f.position.to_tuple() == (record['position']['x'], record['position']['y'])
                    assert f.velocity.to_tuple() == (record['velocity']['x'], record['velocity']['y'])
                    assert str(f.state) == record['state'] and f.grounded == record['grounded']
                    assert f.stocks == record['stocks'] and f.damage_percent == record['damage_percent']
                front = screen.front(r)
                if index == 0 or (index + 1) % 600 == 0:
                    assert np.array_equal(front[..., :3], r.canvas.pixels[..., :3])
                frames.append(digest(front))
                send(front)
            r.flip = present
            game.run(max_frames=TICKS)
        assert len(frames) == TICKS and driver.record()['actions_sha256'] == target['actions_sha256']
        if screen.kind == 'offscreen':
            assert screen.lib.presents == TICKS
        meta = dict(driver.record(), sources=sources(), renderer=mode(r), transport=screen.kind, frames=len(frames),
                    fps=CONFIG.target_fps, size=SIZE, matched_ticks=len(expected), trace_file=target['file_sha256'],
                    file_sha256=digest(mp4.read_bytes()))
        print('F6 capture', meta, flush=True)
        save(out / 'clip.json', dict(meta, frame_bgrx_sha256=frames))


# Prior art — Bellard et al. FFmpeg (2000), ITU-T H.264 (2003). PS4 reconciles decode and game counts.
# Unverified — lead to check "ffprobe count_frames nb_read_frames H.264".
def verify(out):
    mp4 = out / 'clip_match.mp4'
    cmd = ['/usr/bin/ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format',
           '-of', 'json', str(mp4)]
    result = json.loads(subprocess.check_output(cmd, timeout=150))
    save(out / 'ffprobe.json', result)
    s, = result['streams']
    assert s['codec_type'] == 'video' and s['codec_name'] == 'h264'
    assert (s['width'], s['height']) == SIZE
    assert int(s['nb_frames']) == int(s['nb_read_frames']) == TICKS
    assert s['avg_frame_rate'] == s['r_frame_rate'] == '60/1' and float(s['duration']) == 60
    assert float(result['format']['duration']) == 60
    assert digest(mp4.read_bytes()) == load(out / 'clip.json')['file_sha256']
    print('F6 verified', s['codec_name'], SIZE, s['avg_frame_rate'], s['duration'], 's', s['nb_read_frames'], 'frames')


if __name__ == '__main__':
    destination = folder(sys.argv[1])
    capture(destination, folder(sys.argv[2]) if len(sys.argv) > 2 else destination)
    verify(destination)
