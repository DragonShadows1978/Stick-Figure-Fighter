"""Live game and raster tests for PS3."""
from dataclasses import replace
from math import dist
import sys

import numpy as np
import pytest

import main
import renderer
from artifacts.ps3.tools.stagekit import display, mode
from art_surface import Surface
from fighter_animation import Animator, FEET, SOLE, STRIDE, project
from fighter_art import FighterArt
from fighter_rig import pose_at
from game_engine import FighterState, GameLoop, InputState, create_game
from sprite_system import CHARACTER_TO_PALETTE, LAST, SCALE, Pose, SpriteSystem


# Prior art — SFF PS1 integration tests (2026), pytest (2024) parametrization and call observation.
# PS3 checks real CLI paints and front buffers. Unverified — lead to check "pytest parametrization monkeypatch".
@pytest.mark.parametrize('args,expected', [
    ([], 'rig'), (['--sprites'], 'sprites'), (['--procedural'], 'procedural'), (['--use-sprites'], 'sprites')
])
def test_command_line_renderer(monkeypatch, args, expected):
    paints = []
    presents = []
    for parent, name, kind in ((FighterArt, 'draw', 'rig'), (Pose, 'draw', 'sprites'),
                               (renderer, 'get_pose_for_state', 'procedural')):
        def observe(*a, func=getattr(parent, name), path=kind, **kw):
            paints.append(path)
            return func(*a, **kw)
        monkeypatch.setattr(parent, name, observe)
    flip = renderer.X11Renderer.flip
    with display() as screen:
        def present(r):
            flip(r)
            presents.append(mode(r))
            assert np.array_equal(screen.front(r)[...,:3], r.canvas.pixels[...,:3])
        monkeypatch.setattr(renderer.X11Renderer, 'flip', present)
        monkeypatch.setattr(sys, 'argv', ['main.py', '--quick', '--p1', 'RUSH', '--p2', 'ZONE',
                                         '--max-frames', '1', *args])
        main.main()
    assert presents == [expected]
    assert paints == [expected, expected]


@pytest.fixture(scope='module')
def sprites():
    return SpriteSystem()


# Prior art — SFF animations.js run track and game_engine physics (2026). PS3 checks both step directions
# against the two opposing ankle excursions, including wrap, a stop and a change of speed.
@pytest.mark.parametrize('character', [k.name for k in CHARACTER_TO_PALETTE])
@pytest.mark.parametrize('state', [FighterState.WALKING, FighterState.RUNNING])
def test_phase_tracks_measured_distance_per_tick(character, state, sprites):
    game = create_game('final_destination', character, 'RUSH')
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    f.state = state
    speed = f.stats.walk_speed if state == FighterState.WALKING else f.stats.run_speed
    actor = Animator(f)
    old = actor.advance(sprites, game.stage)
    a, b = pose_at('run', 0.), pose_at('run', .5)
    distance = SCALE * (b['lAnkle'].real-a['lAnkle'].real+a['rAnkle'].real-b['rAnkle'].real)
    assert distance == pytest.approx(STRIDE, abs=1e-12)
    wraps = 0
    for velocity in [speed]*38 + [0., .25*speed, .5*speed] + [-speed]*38:
        x = f.position.x
        f.facing_right = velocity >= 0
        f.velocity.x = velocity
        loop._apply_physics(f)
        f.state_frame += 1
        frame = actor.advance(sprites, game.stage)
        actual = (frame.phase-old.phase) % 1
        assert actual == pytest.approx(abs(f.position.x-x)/distance, abs=1e-12)
        assert frame.joints == pose_at('run', frame.phase)
        wraps += int(frame.phase < old.phase)
        old = frame
    assert wraps >= 2


@pytest.mark.parametrize('gap', [1, 2])
def test_brief_idle_keeps_stride_and_continuous_blend(gap, sprites):
    game = create_game('battlefield', 'RUSH', 'ZONE')
    f = game.fighters[0]
    actor = Animator(f)
    f.state = FighterState.WALKING
    for _ in range(9):
        f.position.x += f.stats.walk_speed
        last = actor.advance(sprites, game.stage)
    f.state = FighterState.IDLE
    for i in range(gap):
        bridge = actor.advance(sprites, game.stage)
        assert bridge.blend == i+1
        assert bridge.joints != pose_at('idle', bridge.phase)
    f.state = FighterState.RUNNING
    f.state_frame = 0
    f.position.x += f.stats.run_speed
    resume = actor.advance(sprites, game.stage)
    assert resume.blend == gap+1
    assert resume.phase == pytest.approx((last.phase+f.stats.run_speed/STRIDE)%1, abs=1e-12)
    for _ in range(8-gap-1):
        f.position.x += f.stats.run_speed
        resume = actor.advance(sprites, game.stage)
    assert not resume.blend and resume.joints == pose_at('run', resume.phase)


@pytest.mark.parametrize('gap', [1, 2])
def test_actual_attacks_blend_through_brief_idle(gap, sprites):
    game = create_game('battlefield', 'RUSH', 'ZONE')
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    actor = Animator(f)

    def step(**keys):
        f.input = InputState(**keys)
        assert loop.step()
        pose = actor.advance(sprites, game.stage)
        assert pose.phase == sprites._phase(f, game.stage) / LAST
        if not pose.blend:
            assert pose.joints == pose_at(pose.move, pose.phase)
        return pose

    start = step(attack=True, right=True)
    assert start.move == 'hook'
    for _ in range(f.current_attack.total_frames-1):
        end = step()
    assert end.phase == 1
    for i in range(gap):
        bridge = step()
        assert bridge.move == 'idle' and bridge.blend == i+1
        assert abs(bridge.joints['lWrist']-end.joints['lWrist']) < 12
    first = step(attack=True, down=True)
    assert first.move == 'kick' and first.blend == gap+1
    assert first.joints != pose_at(first.move, first.phase)
    for _ in range(8):
        next_frame = step()
    assert not next_frame.blend and next_frame.phase > .5


def test_turn_projection_is_continuous_visible_and_reversible(sprites):
    game = create_game('battlefield', 'RUSH', 'ZONE')
    f = game.fighters[0]
    actor = Animator(f)
    previous = actor.advance(sprites, game.stage)
    for goal in (-1, 1):
        f.facing_right = goal == 1
        for count in range(1, 9):
            frame = actor.advance(sprites, game.stage)
            assert frame.facing != 0 and 0 < goal*(frame.facing-previous.facing) < 1
            assert frame.joints == previous.joints
            previous = frame
            if frame.facing == goal:
                break
        assert count >= 3 and frame.facing == goal
    for sign in (False, True, False, False, True, False, True, True, True, True, True, True):
        f.facing_right = sign
        frame = actor.advance(sprites, game.stage)
        assert abs(frame.facing-previous.facing) < 1
        previous = frame
    assert frame.facing == 1


def test_flashes_reach_peak_and_recover_without_disappearing(sprites):
    game = create_game('battlefield', 'RUSH', 'ZONE')
    f = game.fighters[0]
    actor = Animator(f)
    old = actor.advance(sprites, game.stage)
    f._damage_flash_frames = 4
    tints = []
    for i in range(50):
        f.invincible_frames = max(0, 25-i) if i>=10 else 0
        f.counter_active = 22<=i<30
        f.super_armor_active = 29<=i<37
        frame = actor.advance(sprites, game.stage)
        assert max(abs(a-b) for a, b in zip(frame.tint, old.tint)) <= .25
        assert abs(sum(frame.tint)-sum(old.tint)) <= .25
        tints.append(frame.tint)
        old = frame
    assert [t[0] for t in tints[:8]] == [.25, .5, .75, 1, .75, .5, .25, 0]
    assert min(t[0] for t in tints[10:22]) > 0
    assert tints[-1] == (0., 0., 0.)
    assert all(max(t[k] for t in tints) > 0 for k in range(3))


def test_freeze_motion_includes_entry_and_exit_on_ground_and_in_air(sprites):
    game = create_game('battlefield', 'RUSH', 'ZONE')
    f = game.fighters[0]
    actor = Animator(f)
    for grounded in (True, False):
        f.grounded = grounded
        offsets = [actor.advance(sprites, game.stage, count).shake for count in (0, 7, 6, 5, 4, 3, 2, 1, 0)]
        assert max(dist(a, b) for a, b in zip(offsets, offsets[1:])) <= 3
        assert offsets[-1] == (0., 0.)
        assert max(v[int(not grounded)] for v in offsets)==3
        assert min(v[int(not grounded)] for v in offsets)<0
        assert all(v[int(grounded)]==0 for v in offsets)


def test_ghost_pause_and_new_match_do_not_advance_or_leak_pose(sprites):
    art = FighterArt(sprites)
    game = create_game('battlefield', 'RUSH', 'ZONE')
    f = game.fighters[0]
    art.sample(f, game.stage, 0)
    f.facing_right = False
    f._damage_flash_frames = 4
    turn = art.sample(f, game.stage, 0)
    assert art.sample(f, game.stage, 0, True) is turn
    art.paused = True
    assert art.sample(f, game.stage, 0) is turn
    assert f._damage_flash_frames == 3
    art.paused = False
    fresh = create_game('battlefield', 'FLEX', 'GRAB')
    reset = art.sample(fresh.fighters[0], fresh.stage, 0)
    assert reset.facing == 1 and not any(reset.tint) and reset.palette == 'ivy'
    assert not reset.blend and reset.trail is None


# Prior art — PS1 test_ps1 (SFF 2026), Cairo (Worth & Packard 2005) raster readback.
# PS3 isolates the contact and smear layers. Unverified — lead to check "Cairo image surfaces".
def test_ground_contact_antialias_and_shadow_across_palettes(sprites):
    art = FighterArt(sprites)
    for name in CHARACTER_TO_PALETTE:
        game = create_game('battlefield', name.name, name.name)
        for f in game.fighters:
            frame = art.sample(f, game.stage, 0)
            pts = project(frame.joints, frame.facing, 100, 160)
            assert max(pts[k].imag for k in FEET)+SOLE == pytest.approx(160)
            plain, shadow = Surface(200, 180), Surface(200, 180)
            for c, floor in ((plain, None), (shadow, 160)):
                art.draw(c, frame, 100, 160, floor=floor, camera=(0, 0))
                c.flush()
            mask = plain.pixels[..., 3]
            assert mask[159].any() and not mask[160:].any()
            assert np.any((mask>0)&(mask<255))
            assert shadow.pixels[160:,:, 3].any()


def test_strike_uses_the_immediately_preceding_pose_for_a_visible_smear(sprites):
    game = create_game('battlefield', 'RUSH', 'ZONE')
    f = game.fighters[0]
    loop = GameLoop(game, headless=True)
    art = FighterArt(sprites)
    f.position.x = 140
    f.position.y = game.stage.main_platform.y-40
    for tick in range(6):
        f.input = InputState(attack=tick==0, up=tick==0)
        assert loop.step()
        frame = art.sample(f, game.stage, 0)
        if tick == 4:
            before = frame
    assert frame.move == 'uppercut' and frame.trail[0] == before.joints
    images = []
    for sample in (frame, replace(frame, trail=None)):
        c = Surface(290, 720)
        art.draw(c, sample, f.position.x, game.stage.main_platform.y, floor=None, camera=(0, 0))
        images.append(c.rgba())
    assert np.any((images[0][..., 3]>0)&(images[1][..., 3]==0))


@pytest.mark.parametrize('state', [FighterState.WALKING, FighterState.RUNNING])
def test_established_stride_does_not_pull_the_body_backwards(sprites, state):
    for char in CHARACTER_TO_PALETTE:
        game = create_game('final_destination', char.name, char.name)
        loop = GameLoop(game, headless=True)
        for f in game.fighters:
            actor = Animator(f)
            f.state = state
            sign = 1 if f.facing_right else -1
            speed = f.stats.walk_speed if state == FighterState.WALKING else f.stats.run_speed
            f.velocity.x = sign*speed
            old = f.position.x
            actor.advance(sprites, game.stage)
            for _ in range(int(3*STRIDE/speed)):
                loop._apply_physics(f)
                f.state_frame += 1
                frame = actor.advance(sprites, game.stage)
                root = f.position.x + frame.plant
                assert (root-old)*sign >= -1e-9
                assert abs(frame.plant) <= f.stats.width/2
                old = root


def test_rapid_retargets_cannot_extend_the_window_indefinitely(sprites):
    game = create_game('battlefield', 'ZONE', 'RUSH')
    f = game.fighters[0]
    actor = Animator(f)
    actor.advance(sprites, game.stage)
    consecutive = 0
    for state in [FighterState.SHIELDING, FighterState.WALKING, FighterState.IDLE]*12:
        f.state = state
        f.state_frame += 1
        frame = actor.advance(sprites, game.stage)
        consecutive = consecutive+1 if frame.blend else 0
        assert frame.blend == consecutive <= 8
        if not frame.blend:
            assert frame.joints == pose_at(frame.move, frame.phase)
