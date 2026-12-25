"""PS5_I (copy of PS5_G) game invocation, display and raster evidence (copied from PS3 stagekit)."""
from contextlib import contextmanager
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
GAME = Path(os.environ.get('PS5I_GAME', ROOT)).resolve()
SIDE = 'proposed' if GAME == ROOT else 'current'
sys.path.insert(0, str(GAME))
import art_surface as art
import input_system
import main
import renderer
from game_engine import CONFIG

PS3 = ROOT / 'artifacts/ps5_final'
BASE = PS3 / SIDE / 'match'
SEED = 20261213
TICKS = 3600
SIZE = 1280, 720
ROSTER = ('RUSH', 'ZONE')
OPEN_TRIES = 50
OPEN_WAIT_S = .1


def setup(path):
    assert Path.cwd() == GAME and os.environ['DISPLAY'] == ':2'
    assert Path(main.__file__).resolve().parent == GAME
    assert os.environ['OPENBLAS_NUM_THREADS'] == '1'
    folder = Path(path).resolve()
    assert folder.is_relative_to(PS3) and folder != PS3
    folder.mkdir(parents=True, exist_ok=True)
    random.seed(SEED)
    np.random.seed(SEED)
    return folder


def load(path):
    return json.loads(path.read_text())


def save(path, record):
    with path.open('x') as dest:
        json.dump(record, dest, allow_nan=False, indent=2)
        dest.write('\n')


# Prior art — NIST (2015) FIPS 180-4. PS3 hashes canonical records and pixels.
# Unverified — lead to check "FIPS 180-4 SHA-256".
def digest(buf):
    return sha256(buf).hexdigest()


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


class Patient:
    """Libx11 proxy whose XOpenDisplay retries refused connections (loaded shared :2)."""

    def __init__(self, lib):
        self._lib = lib

    def XOpenDisplay(self, name):
        for _ in range(OPEN_TRIES):
            handle = self._lib.XOpenDisplay(name)
            if handle:
                return handle
            time.sleep(OPEN_WAIT_S)
        return handle

    def __getattr__(self, name):
        return getattr(self._lib, name)


@contextmanager
def display():
    assert os.environ['DISPLAY'] == ':2'
    prev = renderer._x11, input_system._x11
    renderer._x11 = Patient(prev[0])
    input_system._x11 = Patient(prev[1])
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


# Prior art — Cairo (Worth & Packard 2005) image surfaces and PNG IO. PS3 uses opaque game BGR captures.
# Unverified — lead to check "Cairo image surface PNG".
write_png = art._bind('surface_write_to_png', ct.c_int, ct.c_void_p, ct.c_char_p)
open_png = art._bind('image_surface_create_from_png', ct.c_void_p, ct.c_char_p)
get_width = art._bind('image_surface_get_width', ct.c_int, ct.c_void_p)
get_height = art._bind('image_surface_get_height', ct.c_int, ct.c_void_p)
get_data = art._bind('image_surface_get_data', ct.c_void_p, ct.c_void_p)
get_stride = art._bind('image_surface_get_stride', ct.c_int, ct.c_void_p)


def paste(canvas, pixels, x=0, y=0):
    canvas.flush()
    h, w = pixels.shape[:2]
    region = canvas.pixels[y:y+h, x:x+w]
    region[...] = pixels
    region[..., 3] = 255
    art._dirty(canvas.surface)


def png(path, source):
    if path.exists():
        raise FileExistsError(path)
    if isinstance(source, np.ndarray):
        frame = art.Surface(source.shape[1], source.shape[0])
        paste(frame, source)
    else:
        frame = source
    frame.flush()
    if write_png(frame.surface, os.fsencode(path)):
        raise OSError(path)


def pixels(path):
    surface = open_png(os.fsencode(path))
    try:
        assert not art._surface_status(surface), path
        w, h = get_width(surface), get_height(surface)
        buf = ct.string_at(get_data(surface), h * get_stride(surface))
        return np.frombuffer(buf, dtype='u1').reshape(h, -1)[:, :w*4].reshape(h, w, 4)
    finally:
        art._destroy_surface(surface)
