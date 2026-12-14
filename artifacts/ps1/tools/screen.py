"""PS1 display transport and capture."""
import ctypes as ct
import math
import os
from pathlib import Path

import numpy as np

import input_system
import renderer

# Prior art: Xlib (MIT, 1987), Cairo (Worth & Packard, 2005), Porter & Duff (1984).
# Pixmap copies, CPU paths and source-over. PS1 adapts only the display calls for rule 3.
# Unverified — lead to check: "XCopyArea XSync", "Cairo image surfaces", "compositing digital images".
lib = ct.CDLL("libcairo.so.2")
P, I, D, B = ct.c_void_p, ct.c_int, ct.c_double, ct.c_char_p


def bind(name, result, *args):
    fn = getattr(lib, 'cairo_' + name)
    fn.argtypes = args
    fn.restype = result
    return fn


image_surface = bind('image_surface_create_for_data', P, P, I, I, I, I)
context = bind('create', P, P)
finish_context = bind('destroy', None, P)
finish_surface = bind('surface_destroy', None, P)
flush = bind('surface_flush', None, P)
dirty = bind('surface_mark_dirty', None, P)
write_png = bind('surface_write_to_png', I, P, B)
set_rgb = bind('set_source_rgb', None, P, D, D, D)
width = bind('set_line_width', None, P, D)
cap = bind('set_line_cap', None, P, I)
move = bind('move_to', None, P, D, D)
line = bind('line_to', None, P, D, D)
rect = bind('rectangle', None, P, D, D, D, D)
arc = bind('arc', None, P, D, D, D, D, D)
stroke = bind('stroke', None, P)
fill = bind('fill', None, P)
select = bind('select_font_face', None, P, B, I, I)
size = bind('set_font_size', None, P, D)
show = bind('show_text', None, P, B)
new_path = bind('new_path', None, P)


class Surface:
    def __init__(self, array):
        self.pixels = np.ascontiguousarray(array, dtype='u1')
        h, w, channels = self.pixels.shape
        assert channels == 4
        self.surface = image_surface(self.pixels.ctypes.data, 1, w, h, w * 4)
        self.ctx = context(self.surface)
        width(self.ctx, 3)
        cap(self.ctx, 1)
        select(self.ctx, b'monospace', 0, 0)
        size(self.ctx, 12)

    def color(self, rgb):
        set_rgb(self.ctx, (rgb >> 16 & 255) / 255, (rgb >> 8 & 255) / 255, (rgb & 255) / 255)

    def text(self, x, y, label, rgb, points=14, bold=False):
        self.color(rgb)
        select(self.ctx, b'DejaVu Sans', 0, int(bold))
        size(self.ctx, points)
        move(self.ctx, x, y)
        show(self.ctx, label.encode())
        new_path(self.ctx)

    def read(self):
        flush(self.surface)
        return self.pixels

    def save(self, path):
        path = Path(path)
        if path.exists():
            raise FileExistsError(path)
        if write_png(self.surface, os.fsencode(path)):
            raise OSError(path)

    def __del__(self):
        if getattr(self, 'ctx', None):
            finish_context(self.ctx)
            finish_surface(self.surface)


def canvas(w, h, rgb=0):
    data = np.empty((h, w, 4), np.uint8)
    data.view('<u4').fill(0xff000000 | rgb)
    return Surface(data)


class BufferDisplay:
    kind = 'offscreen'
    window = 2
    pixmap = 3

    def XOpenDisplay(self, name):
        assert name == b':2'
        return 1

    def XCreateSimpleWindow(self, d, root, x, y, w, h, *args):
        self.front = np.empty((h, w, 4), np.uint8)
        return self.window

    def XCreatePixmap(self, d, win, w, h, depth):
        self.back = canvas(w, h)
        self.ctx = self.back.ctx
        return self.pixmap

    def XSetForeground(self, d, gc, pixel):
        self.back.color(pixel)

    def XDrawLine(self, d, buf, gc, x, y, x2, y2):
        move(self.ctx, x + .5, y + .5)
        line(self.ctx, x2 + .5, y2 + .5)
        stroke(self.ctx)

    def XFillRectangle(self, d, buf, gc, x, y, w, h):
        rect(self.ctx, x, y, w, h)
        fill(self.ctx)

    def XDrawRectangle(self, d, buf, gc, x, y, w, h):
        rect(self.ctx, x + .5, y + .5, w, h)
        stroke(self.ctx)

    def XFillArc(self, d, buf, gc, x, y, w, h, a, b):
        arc(self.ctx, x + w/2, y + h/2, w/2, 0, math.tau)
        fill(self.ctx)

    def XDrawArc(self, d, buf, gc, x, y, w, h, a, b):
        arc(self.ctx, x + w/2, y + h/2, w/2, 0, math.tau)
        stroke(self.ctx)

    def XDrawString(self, d, buf, gc, x, y, label, length):
        move(self.ctx, x, y)
        show(self.ctx, label)
        new_path(self.ctx)

    def XCreateImage(self, d, visual, depth, fmt, offset, data, w, h, pad, stride):
        addr = data.value if isinstance(data, P) else data
        return (addr, w, h, stride or w * 4)

    def XPutImage(self, d, buf, gc, image, sx, sy, x, y, w, h):
        addr, iw, ih, stride = image
        array = np.ctypeslib.as_array((ct.c_ubyte * (stride * ih)).from_address(addr))
        array = array.reshape(ih, stride)[:, :4 * iw].reshape(ih, iw, 4)
        dest = self.front if buf == self.window else self.back.read()
        dest[y:y+h, x:x+w] = array[sy:sy+h, sx:sx+w]
        if buf != self.window:
            dirty(self.back.surface)

    def XCopyArea(self, d, buf, win, gc, sx, sy, w, h, x, y):
        assert buf == self.pixmap and win == self.window
        self.front[y:y+h, x:x+w] = self.back.read()[sy:sy+h, sx:sx+w]

    def __getattr__(self, name):
        values = {'XDefaultScreen': 0, 'XRootWindow': 1, 'XDefaultColormap': 1,
                  'XDefaultDepth': 24, 'XWhitePixel': 0xffffff, 'XBlackPixel': 0,
                  'XCreateGC': 1, 'XInternAtom': 1, 'XDefaultVisual': 1,
                  'XPending': 0, 'XAllocColor': 0}
        if name in values:
            return lambda *args: values[name]
        if name in ('XFlush', 'XSync', 'XMapWindow', 'XStoreName', 'XSetWMProtocols',
                    'XSelectInput', 'XSetLineAttributes', 'XFree', 'XFreePixmap',
                    'XFreeGC', 'XDestroyWindow', 'XCloseDisplay'):
            return lambda *args: 1
        raise AttributeError(name)


# Prior art: MIT X11 (1987) XQueryKeymap bitmap. PS1 scripts individual key samples.
class Keyboard:
    def __init__(self, backend):
        self.backend = backend
        self.held = set()
        self.polls = 0
        self.codes = {}

    def __getattr__(self, name):
        return getattr(self.backend, name)

    def XKeysymToKeycode(self, display, symbol):
        if isinstance(self.backend, BufferDisplay):
            return self.codes.setdefault(symbol, 8 + len(self.codes))
        return self.backend.XKeysymToKeycode(display, symbol)

    def XQueryKeymap(self, display, ptr):
        self.polls += 1
        data = bytearray(32)
        for sym in self.held:
            code = self.XKeysymToKeycode(display, sym)
            assert 8 <= code <= 255
            data[code // 8] |= 1 << (code % 8)
        ct.memmove(ptr, bytes(data), 32)
        return 1


class Screen:
    def __init__(self):
        if os.environ.get('DISPLAY') != ':2':
            raise RuntimeError('PS1 requires DISPLAY=:2')
        self.original = renderer._x11
        self.keylib = input_system._x11
        display = self.original.XOpenDisplay(b':2')
        if display:
            self.original.XCloseDisplay(display)
            self.original.XSync.argtypes = [P, I]
            self.original.XSync.restype = I
            self.kind = 'X11 :2'
            self.keys = Keyboard(self.keylib)
        else:
            self.kind = 'offscreen'
            renderer._x11 = BufferDisplay()
            self.keys = Keyboard(renderer._x11)
        input_system._x11 = self.keys
        self.x = renderer._x11
        print('transport:', self.kind)

    def sync(self, r):
        self.x.XSync(r.display, 0)

    def read(self, r):
        if self.kind == 'offscreen':
            return self.x.front.copy()
        handle = self.x.XGetImage(r.display, r.window, 0, 0, r.width, r.height, 0xffffffff, 2)
        if not handle:
            raise RuntimeError('XGetImage failed')
        try:
            h = renderer._XImageHeader.from_address(handle)
            assert h.bits_per_pixel == 32 and h.byte_order == 0
            raw = ct.string_at(h.data, r.height * h.bytes_per_line)
            return np.frombuffer(raw, np.uint8).reshape(r.height, -1)[:, :r.width*4].reshape(r.height, r.width, 4).copy()
        finally:
            self.x.XDestroyImage(handle)

    def close(self):
        renderer._x11 = self.original
        input_system._x11 = self.keylib


def close_game(game):
    game.cleanup()
    r = game.renderer
    r.display = r.gc = r.window = r.buffer = None
