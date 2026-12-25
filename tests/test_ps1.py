"""PS1 regression checks using the supplied graphics and real match steps."""
import ctypes
from contextlib import contextmanager

import numpy as np

from arena_art import Arena
from art_surface import Surface, svg_surface
from artifacts.ps1.tools.screen import Screen
from game_engine import AttackType, FighterState, GameLoop, InputState, Vector2, create_game
from input_system import KeyboardInput, KeyboardStateArray, KeySym
from main import GameMode, StickFighterGame
from renderer import EffectType
from sprite_system import (
    ATTACK_TO_MOVE, CHARACTER_TO_PALETTE, FEET_Y, STATE_TO_MOVE, SpriteSystem, attack_key_ticks, foot_line,
)


# Prior art — SFF tests/test_sprite_system.py and Full_Assets/rig.js (2026).
# PS1 extends the export tests to support, joints, all mapped keys and live attack timing.
def test_all_exported_poses_have_soles_eyes_and_connected_inbetweens():
    system = SpriteSystem()
    moves = {m for m, _, _ in STATE_TO_MOVE.values()} | set(ATTACK_TO_MOVE.values())
    assert moves == set('idle run jump stance hit block jab hook uppercut kick roundhouse'.split())
    for palette in CHARACTER_TO_PALETTE.values():
        for move in moves:
            poses = [system.cache.pose(palette, move, key) for key in range(8)]
            for key, pose in enumerate(poses):
                assert pose.eye.real > pose.head.real
                rgba = system.cache.get(palette, move, key, False)
                alpha = rgba[..., 3]
                rows, cols = np.nonzero(alpha)
                assert 0 < rows.min() and rows.max() == FEET_Y - 1
                assert 0 < cols.min() and cols.max() < alpha.shape[1] - 1
                assert np.array_equal(system.cache.get(palette, move, key, True), rgba[:, ::-1])
            for a, b in zip(poses, poses[1:]):
                assert a.tween(b, 0) is a and a.tween(b, 1) is b
                mid = a.tween(b, .5)
                for i, j in ((0, 1), (1, 2), (3, 4), (5, 13), (6, 11), (7, 8), (8, 9), (9, 10), (11, 12)):
                    assert mid.lines[i][1] == mid.lines[j][0]
                for (u, v), (x, y), (m, n) in zip(a.lines, b.lines, mid.lines):
                    assert abs(abs(n-m) - (abs(v-u)+abs(y-x))/2) < 1e-10


def test_run_interpolates_between_keys_and_across_loop_boundary():
    state = create_game('battlefield', 'RUSH', 'ZONE')
    f = state.fighters[0]
    system = SpriteSystem()
    loop = GameLoop(state, headless=True)
    f.input.right = True
    poses = []
    for _ in range(23):
        loop.step()
        poses.append(system.pose(f))
    assert poses[2] == system.cache.pose('rush', 'run', 1)
    assert len(set(poses[:21])) == 21
    assert poses[:2] == poses[21:]


def test_move_selection_uses_live_attack_keys():
    system = SpriteSystem()
    for char in CHARACTER_TO_PALETTE:
        for direction, attack, move in [
            (None, AttackType.JAB, 'jab'), ('right', AttackType.FORWARD_TILT, 'hook'),
            ('up', AttackType.UP_TILT, 'uppercut'), ('down', AttackType.DOWN_TILT, 'kick'),
            ('right', AttackType.SIDE_SPECIAL, 'roundhouse')
        ]:
            state = create_game('battlefield', char.name, 'ZONE')
            loop = GameLoop(state, headless=True)
            fighter = state.fighters[0]
            special = attack == AttackType.SIDE_SPECIAL
            fighter.input = InputState(attack=not special, special=special)
            if direction:
                setattr(fighter.input, direction, True)
            loop.step()
            data = fighter.current_attack
            assert data.attack_type == attack
            keys = attack_key_ticks(data)
            assert len(set(keys)) == 8 and keys[0] == 0 and keys[-1] == data.total_frames-1
            if data.hitboxes:
                start, end = data.hitboxes[0].active_frames
                assert start <= keys[4] <= end
            for idx, tick in enumerate(keys):
                while fighter.attack_frame < tick:
                    assert loop.step() and fighter.current_attack is data
                pose = system.pose(fighter)
                assert pose is system.cache.pose(CHARACTER_TO_PALETTE[char], move, idx)


def test_takeoff_apex_and_landing_follow_real_platform_crossings():
    system = SpriteSystem()
    for char in CHARACTER_TO_PALETTE:
        for x, floor in ((400, 420), (640, 550)):
            for start in (500, 510):
                state = create_game('battlefield', char.name, 'ZONE')
                f = state.fighters[0]
                f.position = Vector2(x, start)
                loop = GameLoop(state, headless=True)
                prev = foot_line(f, state.stage)
                assert prev == 550
                for tick in range(70):
                    f.input = InputState(jump=tick == 0)
                    assert loop.step()
                    y = foot_line(f, state.stage)
                    assert y < prev if f.velocity.y < 0 else y >= prev
                    assert system.pose(f, state.stage)
                    prev = y
                    if f.grounded:
                        break
                assert f.state == FighterState.LANDING and prev == floor
                for _ in range(7):
                    loop.step()
                assert f.state == FighterState.IDLE and system._resolve_state(f)[0] == 'idle'


def test_passthrough_while_holding_down():
    state = create_game('battlefield', 'RUSH', 'ZONE')
    f = state.fighters[0]
    f.position = Vector2(400, 510)
    loop = GameLoop(state, headless=True)
    for tick in range(70):
        f.input = InputState(jump=tick == 0, down=True)
        loop.step()
        if f.grounded:
            break
    assert f.state == FighterState.LANDING
    assert foot_line(f, state.stage) == state.stage.main_platform.y


# Prior art — Porter & Duff (1984), Cairo (Worth & Packard 2005), librsvg (GNOME 2019).
# PS1 checks the game surface, edge clipping and cached arena layers against live pixels.
# Unverified — lead to check "Porter Duff source over", "Cairo image surface", "librsvg render_document".
def test_cairo_premultiplication_and_clipped_source_over():
    c = Surface(4, 4)
    c.clear((0, 0, 128))
    image = svg_surface(3, 3, '<rect width="3" height="3" fill="red" opacity=".5"/>')
    c.image(Surface.from_rgba(image.rgba()), -1, 2)
    rgba = c.rgba()
    assert np.all(rgba[2:, :2] == (128, 0, 64, 255))
    assert np.all(rgba[:2] == (0, 0, 128, 255))
    assert np.all(rgba[:, 2:] == (0, 0, 128, 255))


def test_both_arenas_move_the_scenery_and_hold_the_platforms():
    for stage, count in (('battlefield', 4), ('final_destination', 1)):
        state = create_game(stage, 'RUSH', 'ZONE')
        arena = Arena(state.stage, 1280, 720)
        assert len(arena.roofs) == count and len(arena.layers) == 3
        surface = Surface(1280, 720)
        arena.draw(surface, state.fighters, (0, 0))
        surface.flush()
        start = surface.pixels.copy()
        state.fighters[0].position.x += 300
        arena.draw(surface, state.fighters, (0, 0))
        surface.flush()
        assert np.any(start[:400] != surface.pixels[:400])
        assert np.array_equal(start[555:590, 300:900], surface.pixels[555:590, 300:900])
        arena.draw(surface, state.fighters, (4, -2))
        surface.flush()
        assert np.array_equal(start[555:590, 300:900], surface.pixels[553:588, 304:904])


# Prior art — MIT X11 (1987) XQueryKeymap, SFF GameLoop and PS1 screen.py (2026).
# PS1 exercises the complete binary map, presentation boundaries, input edges and combat callbacks.
# Unverified — lead to check "XQueryKeymap keys_return", "Xlib XCopyArea".
def test_keymap_reads_high_bits_after_nul_bytes():
    keyboard = KeyboardInput.__new__(KeyboardInput)
    keyboard.display = None
    keyboard._keymap = KeyboardStateArray()
    assert ctypes.sizeof(keyboard._keymap) == 32
    keyboard._keysym_to_keycode = {KeySym.Space: 65, KeySym.Left: 255, KeySym.k: 254}
    raw = bytearray(32)
    raw[8], raw[-1] = 2, 128
    ctypes.memmove(ctypes.byref(keyboard._keymap), bytes(raw), 32)
    assert keyboard.is_key_pressed(KeySym.Space)
    assert keyboard.is_key_pressed(KeySym.Left)
    assert not keyboard.is_key_pressed(KeySym.k)


@contextmanager
def match(**kwargs):
    screen = Screen()
    try:
        game = StickFighterGame(display_name=':2', skip_menus=True, p1_character='RUSH',
                                p2_character='ZONE', **kwargs)
        try:
            yield screen, game
        finally:
            game.cleanup()
    finally:
        screen.close()


def test_one_composed_present_and_one_poll_per_tick_including_countdown():
    with match() as (screen, game):
        r = game.renderer
        assert r.use_sprites and r.arena and (r.width, r.height) == (1280, 720)
        original_flip = r.flip
        flips = []

        def present():
            original_flip()
            flips.append(game.game_state.frame)

        r.flip = present
        for _ in range(270):
            game._handle_countdown()
        assert flips == [0] * 270 and game.mode == GameMode.MATCH
        before = screen.keys.polls
        state = game.game_state
        p1, p2 = state.fighters
        x = p1.position.x
        screen.keys.held = {KeySym.d, KeySym.Return, 0xffc7}
        game._match_tick()
        assert p1.position.x > x and p2.velocity.y < 0 and game.show_fps
        screen.keys.held = {KeySym.p}
        game._match_tick()
        game._match_tick()
        assert state.paused
        screen.keys.held.clear()
        game._match_tick()
        screen.keys.held = {KeySym.p, KeySym.j}
        game._match_tick()
        assert not state.paused and p1.state == FighterState.ATTACKING
        assert screen.keys.polls - before == 5 and flips[270:] == [1, 1, 1, 1, 2]
        game._on_render(state, present=False)
        assert len(flips) == 275
        r.render(state)
        assert len(flips) == 276
        screen.sync(r)
        assert np.array_equal(screen.read(r)[..., :3], r.canvas.pixels[..., :3])


def test_hit_flash_dodge_and_projectile_paths():
    with match() as (screen, game):
        r = game.renderer
        state = game.game_state
        p1, p2 = state.fighters
        p2.damage_percent = 12.
        events = set()
        for i in range(135):
            p1.input = InputState(right=i < 40, attack=i in (41, 69), jump=i == 88)
            p2.input = InputState(left=i < 40, special=i == 112, shield=i == 52)
            game.game_loop.step()
            game._on_render(state)
            if any(effect.effect_type == EffectType.HIT_SPARK for effect in r.effects):
                events.add('spark')
            if getattr(p2, '_damage_flash_frames', 0):
                events.add('flash')
            if p2.state == FighterState.DODGING and p2.invincible_frames and r.fighter_afterimages.get(1):
                events.add('dodge')
            if len(r.knockback_trails.get(1, ())) > 1:
                events.add('knockback')
            if state.projectiles and r.projectile_trails:
                events.add('projectile')
        assert events == {'spark', 'flash', 'dodge', 'knockback', 'projectile'}
        assert p2.damage_percent > 0


def test_procedural_flag_renders_without_the_vector_cache():
    with match(use_sprites=False) as (screen, game):
        r = game.renderer
        assert not r.use_sprites and r.arena is None and r.sprite_system is None
        state = game.game_state
        r.render(state)
        image = screen.read(r)
        state.fighters[0].position.x += 120
        r.render(state)
        assert np.any(image[410:550, 420:530] != screen.read(r)[410:550, 420:530])
        r.close()
        r.close()


# Prior art — SFF test_effects_comprehensive.py (2026), GLFW sticky keys (2013).
# PS1 uses short events alongside held-key sampling. Unverified — lead to check "GLFW 3 sticky keys".
def test_interpoll_tap_acts_once_and_late_events_do_not_extend_a_press():
    with match() as (screen, game):
        manager = game.input_manager
        f = game.game_state.fighters[0]
        code = manager.keyboard._keysym_to_keycode[KeySym.j]
        pair = [(code, KeySym.j, True), (code, KeySym.j, False)]
        manager.poll(pair)
        manager.update_fighter(f, 0)
        game.game_loop.step()
        assert f.input.attack and f.state == FighterState.ATTACKING
        manager.poll()
        assert not manager.keyboard.is_key_pressed(KeySym.j)
        screen.keys.held = {KeySym.j}
        manager.poll()
        assert manager.keyboard.is_key_pressed(KeySym.j)
        screen.keys.held.clear()
        manager.poll(pair)
        assert not manager.keyboard.is_key_pressed(KeySym.j)


def test_defensive_effects_render_on_real_special_moves():
    with match() as (screen, game):
        for chars, down in [(('RUSH', 'FLEX'), True), (('GRAB', 'ZONE'), False)]:
            state = create_game('battlefield', *chars)
            game.game_state = game.game_loop.state = state
            f1, f2 = state.fighters
            game._on_render(state)
            base = screen.read(game.renderer)
            f1.input = InputState(special=True, down=down)
            f2.input = InputState(special=down, down=down, shield=not down)
            game.game_loop.step()
            game._on_render(state)
            frame = screen.read(game.renderer)
            if down:
                assert f1.counter_active and f2.reflector_active
                colors = [(100, 150, 255), (100, 255, 255)]
            else:
                assert f1.super_armor_active and f2.state == FighterState.SHIELDING
                colors = [(255, 200, 50), (100, 200, 100)]
            for f, ink in zip((f1, f2), colors):
                x = int(f.position.x)
                region = np.s_[400:555, x-75:x+75, 2::-1]
                assert not np.all(base[region] == ink, axis=2).any()
                assert np.all(frame[region] == ink, axis=2).any()


def test_landing_dust_lifetime_and_contact():
    with match() as (screen, game):
        state, r = game.game_state, game.renderer
        f = state.fighters[0]
        f.position.x = 640
        for i in range(70):
            f.input = InputState(jump=i == 0)
            game.game_loop.step()
            game._on_render(state)
            if f.state == FighterState.LANDING:
                break
        dust, = [e for e in r.effects if e.effect_type == EffectType.LANDING_DUST]
        assert dust.y == state.stage.main_platform.y and dust.x == f.position.x
        for _ in range(dust.duration - dust.frame):
            game.game_loop.step()
            game._on_render(state)
        assert dust not in r.effects


def test_mirror_markers_add_identity_without_changing_palette():
    with match() as (screen, game):
        state = create_game('battlefield', 'FLEX', 'FLEX')
        r = game.renderer
        r.prepare_stage(state.stage)
        r.clear()
        r._mirror_labels(state.fighters)
        r.canvas.flush()
        p1, p2 = state.fighters
        assert r._ink(p1) == r._ink(p2)
        a, b = (r.canvas.pixels[:, int(f.position.x)-14:int(f.position.x)+14, :3] for f in (p1, p2))
        assert a.any() and b.any() and not np.array_equal(a, b)
        r.clear()
        r._mirror_labels(game.game_state.fighters)
        r.canvas.flush()
        assert not r.canvas.pixels[..., :3].any()
