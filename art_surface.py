"""CPU drawing surfaces for the game."""
from __future__ import annotations

import ctypes as ct
import math

import numpy as np


# Prior art — Cairo (Worth & Packard 2005) and Porter & Duff (1984) source-over.
# PS1 binds CPU image compositing to the game's NumPy storage and X11 pixel layout.
# Unverified — lead to check "Cairo image surface create for data" and "compositing digital images".
_cairo = ct.CDLL('libcairo.so.2')
_P, _I, _D, _S = ct.c_void_p, ct.c_int, ct.c_double, ct.c_char_p


def _bind(name, result, *args):
    func = getattr(_cairo, 'cairo_' + name)
    func.restype = result
    func.argtypes = args
    return func


_create_surface = _bind('image_surface_create_for_data', _P, _P, _I, _I, _I, _I)
_surface_status = _bind('surface_status', _I, _P)
_create = _bind('create', _P, _P)
_destroy = _bind('destroy', None, _P)
_destroy_surface = _bind('surface_destroy', None, _P)
_flush = _bind('surface_flush', None, _P)
_dirty = _bind('surface_mark_dirty', None, _P)
_save = _bind('save', None, _P)
_restore = _bind('restore', None, _P)
_source = _bind('set_source_surface', None, _P, _P, _D, _D)
_color = _bind('set_source_rgba', None, _P, _D, _D, _D, _D)
_paint = _bind('paint', None, _P)
_move = _bind('move_to', None, _P, _D, _D)
_line = _bind('line_to', None, _P, _D, _D)
_rect = _bind('rectangle', None, _P, _D, _D, _D, _D)
_arc = _bind('arc', None, _P, _D, _D, _D, _D, _D)
_width = _bind('set_line_width', None, _P, _D)
_cap = _bind('set_line_cap', None, _P, _I)
_join = _bind('set_line_join', None, _P, _I)
_stroke = _bind('stroke', None, _P)
_fill = _bind('fill', None, _P)
_font = _bind('select_font_face', None, _P, _S, _I, _I)
_size = _bind('set_font_size', None, _P, _D)
_text = _bind('show_text', None, _P, _S)
_extents = _bind('text_extents', None, _P, _S, _P)
_new = _bind('new_path', None, _P)
_close = _bind('close_path', None, _P)
_scale = _bind('scale', None, _P, _D, _D)
_translate = _bind('translate', None, _P, _D, _D)
_curve = _bind('curve_to', None, _P, _D, _D, _D, _D, _D, _D)


class Surface:
    def __init__(self, width, height):
        self.pixels = np.zeros((height, width, 4), dtype=np.uint8)
        self.surface = _create_surface(self.pixels.ctypes.data, 0, width, height, width * 4)
        if _surface_status(self.surface):
            raise RuntimeError('Cannot create Cairo image surface')
        self.ctx = _create(self.surface)
        _cap(self.ctx, 1)
        _join(self.ctx, 1)
        _width(self.ctx, 3)
        _font(self.ctx, b'monospace', 0, 0)
        _size(self.ctx, 11)

    def __del__(self):
        if getattr(self, 'ctx', None):
            _destroy(self.ctx)
        if getattr(self, 'surface', None):
            _destroy_surface(self.surface)

    def flush(self):
        _flush(self.surface)

    @classmethod
    def from_rgba(cls, rgba):
        h, w = rgba.shape[:2]
        result = cls(w, h)
        alpha = rgba[..., 3:4].astype(np.uint16)
        result.pixels[..., :3] = (rgba[..., 2::-1] * alpha + 127) // 255
        result.pixels[..., 3] = rgba[..., 3]
        _dirty(result.surface)
        return result

    def rgba(self):
        self.flush()
        result = np.empty_like(self.pixels)
        alpha = self.pixels[..., 3:4].astype(np.uint16)
        channels = self.pixels[..., 2::-1].astype(np.uint16)
        result[..., :3] = np.minimum(255, (channels * 255 + alpha // 2) // np.maximum(alpha, 1))
        result[..., 3] = self.pixels[..., 3]
        return result

    def save(self):
        _save(self.ctx)

    def restore(self):
        _restore(self.ctx)

    def color(self, rgb, alpha=1.0):
        r, g, b = rgb
        _color(self.ctx, r / 255, g / 255, b / 255, alpha)

    def clear(self, rgb):
        self.color(rgb)
        _paint(self.ctx)

    def image(self, src, x=0, y=0):
        self.save()
        _source(self.ctx, src.surface, x, y)
        h, w = src.pixels.shape[:2]
        _rect(self.ctx, x, y, w, h)
        _fill(self.ctx)
        self.restore()

    def width(self, value):
        _width(self.ctx, value)

    def line(self, x1, y1, x2, y2):
        _move(self.ctx, x1, y1)
        _line(self.ctx, x2, y2)
        _stroke(self.ctx)

    def rect(self, x, y, w, h, filled=True):
        _rect(self.ctx, x, y, w, h)
        (_fill if filled else _stroke)(self.ctx)

    def circle(self, x, y, r, filled=False):
        if r > 0:
            _arc(self.ctx, x, y, r, 0, math.tau)
            (_fill if filled else _stroke)(self.ctx)

    # Prior art — Cairo (Worth & Packard 2005), Euclidean circle tangents and Bézier (1960s).
    # PS3 adds tapered capsules, ellipses and curved strips. Unverified — lead to check "Cairo arc curve_to".
    def taper(self, a, b, ra, rb):
        v = b - a
        length = abs(v)
        if length <= abs(ra-rb):
            p = a if ra >= rb else b
            self.circle(p.real, p.imag, max(ra, rb), True)
            return
        angle = math.atan2(v.imag, v.real)
        turn = math.acos((ra-rb)/length)
        _arc(self.ctx, a.real, a.imag, ra, angle+turn, angle+math.tau-turn)
        _arc(self.ctx, b.real, b.imag, rb, angle-turn, angle+turn)
        _fill(self.ctx)

    def ellipse(self, x, y, rx, ry):
        _save(self.ctx)
        _translate(self.ctx, x, y)
        _scale(self.ctx, rx, ry)
        _arc(self.ctx, 0, 0, 1, 0, math.tau)
        _restore(self.ctx)
        _fill(self.ctx)

    def ribbon(self, a, b, bow, width):
        _move(self.ctx, a.real, a.imag)
        _curve(self.ctx, (a+bow).real, (a+bow).imag, (b+bow+width).real, (b+bow+width).imag,
               (b+width).real, (b+width).imag)
        _line(self.ctx, (b-width).real, (b-width).imag)
        _curve(self.ctx, (b+bow-width).real, (b+bow-width).imag, (a+bow).real, (a+bow).imag,
               a.real, a.imag)
        _fill(self.ctx)

    def polygon(self, points):
        _move(self.ctx, *points[0])
        for point in points[1:]:
            _line(self.ctx, *point)
        _close(self.ctx)
        _fill(self.ctx)

    def text(self, x, y, label, size=None, bold=False, align=0):
        if size is not None:
            self.save()
            _font(self.ctx, b'DejaVu Sans', 0, int(bold))
            _size(self.ctx, size)
        encoded = label.encode('utf-8')
        if align:
            bounds = (_D * 6)()
            _extents(self.ctx, encoded, bounds)
            x -= align * bounds[4]
        _move(self.ctx, x, y)
        _text(self.ctx, encoded)
        _new(self.ctx)
        if size is not None:
            self.restore()


# Prior art — W3C SVG 1.1 (2011) and librsvg render_document (GNOME 2019).
# PS1 builds sized, reusable arena layers. Unverified — lead to check "librsvg 2.46 render_document".
_rsvg = ct.CDLL('librsvg-2.so.2')
_rsvg.rsvg_handle_new_from_data.argtypes = [_S, ct.c_size_t, _P]
_rsvg.rsvg_handle_new_from_data.restype = _P
_rsvg.rsvg_handle_render_document.argtypes = [_P, _P, _P, _P]
_rsvg.rsvg_handle_render_document.restype = _I
_unref = ct.CDLL('libgobject-2.0.so.0').g_object_unref
_unref.argtypes = [_P]
_unref.restype = None


def svg_surface(width, height, body, x=0, y=0):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="{x} {y} {width} {height}">{body}</svg>').encode()
    target = Surface(width, height)
    handle = _rsvg.rsvg_handle_new_from_data(svg, len(svg), None)
    if not handle:
        raise ValueError('Invalid SVG')
    try:
        viewport = (_D * 4)(0, 0, width, height)
        if not _rsvg.rsvg_handle_render_document(handle, target.ctx, viewport, None):
            raise ValueError('Cannot render SVG')
    finally:
        _unref(handle)
    return target
