"""
Stick Figure Fighter - Sprite System

Loads SVG sprite frames from Full_Assets/sprites, rasterizes them to RGBA
ndarrays using librsvg + cairo, caches them in memory, and resolves a
Fighter's current (palette, move, frame) triple for the renderer.

Used by renderer.X11Renderer when use_sprites=True. The game's original
procedural line-drawn rendering path remains fully intact and is used
when sprites are disabled or unavailable.

Architecture:
    SpriteCache  — owns the RGBA ndarray cache keyed by (palette, move, frame).
                   Loads lazily per (palette, move); 8 frames loaded together.
    SpriteSystem — public façade used by the renderer. Resolves Fighter state
                   to a sprite ndarray and handles horizontal flipping.

Sprite files live under <SPRITE_ROOT>/<palette>/frames/<move>_fNN.svg.
Each frame is 180x260 px with viewBox "-90 -230 180 260" (feet at y=0, origin
x-centered), matching the game's fighter-position coordinate frame.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np

# librsvg + cairo for SVG rasterization
import cairo
import gi
gi.require_version('Rsvg', '2.0')
from gi.repository import Rsvg  # type: ignore

from characters import CharacterType
from game_engine import Fighter, FighterState


# Sprite asset constants
SPRITE_ROOT = Path(__file__).parent / "Full_Assets" / "sprites"
SPRITE_WIDTH = 180
SPRITE_HEIGHT = 260
SPRITE_FRAME_COUNT = 8  # frames per move: _f01 .. _f08

# Sprite's coordinate system: viewBox "-90 -230 180 260"
# -> feet sit at sprite-local (90, 230). Use these to anchor to fighter.position.
FEET_X = 90
FEET_Y = 230


# CharacterType -> sprite palette folder
CHARACTER_TO_PALETTE: Dict[CharacterType, str] = {
    CharacterType.RUSH: 'rush',
    CharacterType.ZONE: 'zone',
    CharacterType.GRAB: 'pyre',   # orange/heavy palette
    CharacterType.FLEX: 'ivy',    # green/balanced palette
}


# FighterState -> (move_name, loop, game-frames-per-sprite-frame)
# Only states that exist in game_engine.FighterState are listed; others fall
# back to 'idle' via .get() in _resolve_state().
STATE_TO_MOVE: Dict[FighterState, Tuple[str, bool, int]] = {
    FighterState.IDLE:        ('idle',       True,  4),
    FighterState.ENTERING:    ('idle',       True,  4),
    FighterState.WALKING:     ('run',        True,  3),
    FighterState.RUNNING:     ('run',        True,  2),
    FighterState.JUMPING:     ('jump',       False, 3),
    FighterState.FALLING:     ('jump',       False, 4),
    FighterState.LANDING:     ('jump',       False, 2),
    FighterState.ATTACKING:   ('jab',        False, 3),
    FighterState.SPECIAL:     ('roundhouse', False, 3),
    FighterState.HITSTUN:     ('hit',        False, 3),
    FighterState.SHIELDING:   ('block',      False, 3),
    FighterState.DODGING:     ('stance',     True,  3),
    FighterState.DODGE:       ('stance',     True,  3),
    FighterState.COUNTER:     ('stance',     True,  3),
    FighterState.REFLECTING:  ('stance',     True,  3),
    FighterState.SHIELD_STUN: ('hit',        False, 4),
    FighterState.CROUCH:      ('stance',     True,  4),
    FighterState.GRABBING:    ('stance',     True,  3),
    FighterState.GRABBED:     ('hit',        False, 4),
    FighterState.LEDGE:       ('stance',     True,  4),
}


class SpriteCache:
    """In-memory RGBA cache keyed by (palette, move, frame, flipped).

    Uses librsvg to rasterize each SVG through cairo into a BGRA surface,
    then converts to a clean RGBA ndarray. Horizontal flips are computed
    lazily (numpy slice, trivial cost) and cached.
    """

    def __init__(self, root: Path = SPRITE_ROOT):
        self.root = root
        self._cache: Dict[Tuple[str, str, int, bool], np.ndarray] = {}
        self._missing: set = set()  # (palette, move) pairs with no files
        self._loaded_moves: set = set()  # (palette, move) pairs already scanned

    def get(self, palette: str, move: str, frame: int, flipped: bool) -> Optional[np.ndarray]:
        """Return RGBA ndarray for this sprite, or None if asset is missing."""
        key = (palette, move, frame, flipped)
        if key in self._cache:
            return self._cache[key]

        # Load all 8 frames for this (palette, move) together (warms cache).
        if (palette, move) not in self._loaded_moves:
            self._load_move(palette, move)

        if key in self._cache:
            return self._cache[key]

        # Try the non-flipped base, produce flip lazily.
        base_key = (palette, move, frame, False)
        if flipped and base_key in self._cache:
            flipped_arr = np.ascontiguousarray(self._cache[base_key][:, ::-1, :])
            self._cache[key] = flipped_arr
            return flipped_arr
        return None

    def _load_move(self, palette: str, move: str) -> None:
        """Rasterize all 8 frames of a (palette, move) and cache them.

        Marks (palette, move) as loaded ONLY if every present SVG frame
        rasterized successfully. Partial failures leave the move unmarked
        so the next get() retries — otherwise a transient rasterize error
        permanently breaks the move.
        """
        move_dir = self.root / palette / "frames"
        if not move_dir.is_dir():
            self._missing.add((palette, move))
            self._loaded_moves.add((palette, move))
            return

        loaded_any = False
        any_failure = False
        for i in range(1, SPRITE_FRAME_COUNT + 1):
            svg_path = move_dir / f"{move}_f{i:02d}.svg"
            if not svg_path.is_file():
                continue
            rgba = self._rasterize_svg(svg_path)
            if rgba is None:
                any_failure = True
                continue
            # Cache 0-indexed frame number.
            self._cache[(palette, move, i - 1, False)] = rgba
            loaded_any = True

        if not loaded_any:
            self._missing.add((palette, move))
        # Only mark the move fully loaded if no frame failed. Otherwise let
        # the next get() retry so a transient failure doesn't stick.
        if not any_failure:
            self._loaded_moves.add((palette, move))

    def _rasterize_svg(self, svg_path: Path) -> Optional[np.ndarray]:
        """Rasterize a single SVG to an RGBA ndarray (H, W, 4) uint8."""
        try:
            svg_bytes = svg_path.read_bytes()
            handle = Rsvg.Handle.new_from_data(svg_bytes)
        except Exception as e:
            print(
                f"[sprite_system] WARN: failed to read/parse {svg_path}: {e}",
                file=sys.stderr,
            )
            return None

        surface = cairo.ImageSurface(
            cairo.FORMAT_ARGB32, SPRITE_WIDTH, SPRITE_HEIGHT
        )
        ctx = cairo.Context(surface)
        # Rsvg handles the viewBox -> surface-pixel transform itself.
        # With viewBox "-90 -230 180 260" and a 180x260 surface, SVG origin
        # (0,0) ends up at surface pixel (FEET_X, FEET_Y) automatically.
        try:
            handle.render_cairo(ctx)
        except Exception as e:
            print(
                f"[sprite_system] WARN: librsvg render failed for {svg_path}: {e}",
                file=sys.stderr,
            )
            return None

        buf = surface.get_data()
        # cairo FORMAT_ARGB32 is premultiplied BGRA in little-endian memory.
        bgra = np.frombuffer(buf, dtype=np.uint8).reshape(SPRITE_HEIGHT, SPRITE_WIDTH, 4)
        # Un-premultiply and reorder to straight RGBA.
        rgba = np.empty_like(bgra)
        a = bgra[..., 3:4].astype(np.float32)
        # Avoid divide-by-zero; keep zero-alpha pixels fully transparent.
        safe_a = np.where(a == 0, 1.0, a)
        rgba[..., 0] = np.clip(bgra[..., 2].astype(np.float32) * 255.0 / safe_a[..., 0], 0, 255).astype(np.uint8)
        rgba[..., 1] = np.clip(bgra[..., 1].astype(np.float32) * 255.0 / safe_a[..., 0], 0, 255).astype(np.uint8)
        rgba[..., 2] = np.clip(bgra[..., 0].astype(np.float32) * 255.0 / safe_a[..., 0], 0, 255).astype(np.uint8)
        rgba[..., 3] = bgra[..., 3]
        # Zero-alpha pixels: force color to 0 (no artifacts from division).
        mask = (bgra[..., 3:4] == 0)
        rgba = np.where(mask, 0, rgba).astype(np.uint8)
        return np.ascontiguousarray(rgba)

    def preload_palette(self, palette: str, moves=None) -> int:
        """Eagerly load all moves for a palette. Returns frames loaded."""
        if moves is None:
            moves = ('idle', 'stance', 'run', 'jump', 'jab', 'hook', 'uppercut',
                     'kick', 'roundhouse', 'block', 'hit', 'ko')
        before = len(self._cache)
        for move in moves:
            if (palette, move) not in self._loaded_moves:
                self._load_move(palette, move)
        return len(self._cache) - before

    def stats(self) -> dict:
        return {
            'cached_sprites': len(self._cache),
            'loaded_moves': len(self._loaded_moves),
            'missing_moves': len(self._missing),
        }


class SpriteSystem:
    """Public façade used by the X11Renderer to resolve and fetch sprites.

    The renderer should call `get_sprite(fighter)` per frame per fighter;
    the cache makes this effectively free after the first few game frames.
    """

    def __init__(self, root: Path = SPRITE_ROOT, preload: bool = True):
        self.root = root
        self.cache = SpriteCache(root)
        self.enabled = self.root.is_dir()
        if self.enabled and preload:
            # Warm cache with the four palettes the game actually uses.
            for palette in CHARACTER_TO_PALETTE.values():
                self.cache.preload_palette(palette)

    def has_sprite(self, fighter: Fighter) -> bool:
        """True if we have a usable sprite for this fighter's state."""
        if not self.enabled:
            return False
        palette = self._resolve_palette(fighter)
        if palette is None:
            return False
        move, _, _ = self._resolve_state(fighter)
        frame_idx = self._resolve_frame_index(fighter, move)
        return self.cache.get(palette, move, frame_idx, flipped=False) is not None

    def get_sprite(self, fighter: Fighter) -> Optional[np.ndarray]:
        """Return the RGBA ndarray to blit for this fighter, or None."""
        if not self.enabled:
            return None
        palette = self._resolve_palette(fighter)
        if palette is None:
            return None
        move, _, _ = self._resolve_state(fighter)
        frame_idx = self._resolve_frame_index(fighter, move)
        # Sprites are drawn facing right by default; flip for facing_left.
        flipped = not fighter.facing_right
        arr = self.cache.get(palette, move, frame_idx, flipped=flipped)
        if arr is not None:
            return arr
        # Graceful fallback: try idle frame 0 of the same palette.
        return self.cache.get(palette, 'idle', 0, flipped=flipped)

    def _resolve_palette(self, fighter: Fighter) -> Optional[str]:
        # Fighter.stats.character_type is a string like "RUSH" (see game_engine.py).
        stats = getattr(fighter, 'stats', None)
        name = getattr(stats, 'character_type', None) if stats else None
        if isinstance(name, CharacterType):
            return CHARACTER_TO_PALETTE.get(name)
        if isinstance(name, str):
            try:
                return CHARACTER_TO_PALETTE.get(CharacterType[name])
            except KeyError:
                return None
        # Fallback: some test codepaths set fighter.character_type directly.
        direct = getattr(fighter, 'character_type', None)
        if isinstance(direct, CharacterType):
            return CHARACTER_TO_PALETTE.get(direct)
        return None

    def _resolve_state(self, fighter: Fighter) -> Tuple[str, bool, int]:
        return STATE_TO_MOVE.get(fighter.state, ('idle', True, 4))

    def _resolve_frame_index(self, fighter: Fighter, move: str) -> int:
        """Map fighter.state_frame (game frames in state) to sprite frame 0..7."""
        _, loop, fpf = STATE_TO_MOVE.get(fighter.state, ('idle', True, 4))
        state_frame = getattr(fighter, 'state_frame', 0) or 0
        idx = state_frame // max(fpf, 1)
        if loop:
            return idx % SPRITE_FRAME_COUNT
        # Non-looping: clamp to last frame.
        return min(idx, SPRITE_FRAME_COUNT - 1)

    def stats(self) -> dict:
        return {'enabled': self.enabled, **self.cache.stats()}
