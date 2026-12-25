"""PS5 walk: planted feet, weight, starts, stops, turns and the pose-source flag."""
from math import atan2, degrees
import sys

import pytest

import main
from fighter_animation import Animator, project
from fighter_art import FighterArt
from fighter_gait import Gait
from fighter_rig import pose_at
from game_engine import CONFIG, FighterState, GameLoop, InputState, create_game
from sprite_system import LAST, SCALE, SpriteSystem, foot_line

SOLE = 5.
UPPER = ('shoulderMid', 'neckEnd', 'headCenter', 'lShoulder', 'rShoulder', 'lElbow', 'lWrist', 'rElbow', 'rWrist')
ROSTER = ('RUSH', 'ZONE', 'GRAB', 'FLEX')


@pytest.fixture(scope='module')
def sprites():
    return SpriteSystem()


def play(sprites, character, script, source='gait', stage='final_destination'):
    game = create_game(stage, character, 'ZONE' if character != 'ZONE' else 'RUSH')
    loop = GameLoop(game, headless=True)
    me, other = game.fighters
    me.position.x, other.position.x = 300., 1040.
    art = FighterArt(sprites, source)
    rows = []
    for ticks, keys in script:
        for _ in range(ticks):
            me.input = InputState(**keys)
            other.input = InputState()
            if keys.get('run'):
                me.input = InputState()
                me.state = FighterState.RUNNING
                me.velocity.x = me.stats.run_speed / CONFIG.friction
            assert loop.step()
            frame = art.sample(me, game.stage, game.hit_freeze_frames)
            actor = art.players[me.player_id]
            pts = project(frame.joints, frame.facing, me.position.x + frame.plant + frame.shake[0],
                          actor.floor + frame.shake[1])
            rows.append(dict(frame=frame, pts=pts, x=me.position.x, grounded=me.grounded, state=me.state,
                             ground=foot_line(me, game.stage), right=me.facing_right,
                             move=sprites._resolve_state(me)[0], phase=sprites._phase(me, game.stage) / LAST))
    return rows


def touching(row, side):
    p = row['pts']
    return row['grounded'] and abs(max(p[side + 'Ankle'].imag, p[side + 'Toe'].imag) + SOLE - row['ground']) <= .5


def contacts(rows):
    found = []
    for side in 'lr':
        run = None
        for i, row in enumerate(rows):
            if not touching(row, side):
                run = None
                continue
            if run is None:
                run = [side, []]
                found.append(run)
            run[1].append(i)
    return found


def bend(a, b, c, facing):
    u, v = b - a, c - b
    return degrees(atan2(u.real*v.imag - u.imag*v.real, u.real*v.real + u.imag*v.imag)) * (1 if facing > 0 else -1)


WALK = [(20, {}), (70, dict(right=True)), (40, {}), (50, dict(left=True)), (40, {}),
        (30, dict(right=True)), (30, dict(left=True)), (40, {})]


@pytest.mark.parametrize('character', ROSTER)
def test_feet_stay_planted_and_joints_bend_forward(character, sprites):
    rows = play(sprites, character, WALK)
    found = contacts(rows)
    assert len(found) > 12
    for side, frames in found:
        start = rows[frames[0]]['pts'][side + 'Ankle']
        assert max(abs(rows[i]['pts'][side + 'Ankle'] - start) for i in frames) <= 1
    held = [set() for _ in rows]
    for n, (_, frames) in enumerate(found):
        for i in frames:
            held[i].add(n)
    travel = planted = 0.
    for i in range(1, len(rows)):
        step = abs(rows[i]['pts']['pelvis'].real - rows[i-1]['pts']['pelvis'].real)
        travel += step
        planted += step * bool(held[i] & held[i-1])
    assert travel > 300 and planted / travel >= .95
    for row in rows:
        p, f = row['pts'], row['frame'].facing
        for s in 'lr':
            assert bend(p[s + 'Hip'], p[s + 'Knee'], p[s + 'Ankle'], f) >= 0
            assert bend(p[s + 'Shoulder'], p[s + 'Elbow'], p[s + 'Wrist'], f) >= 0


def test_walk_has_bob_knee_give_counter_swing_and_lean(sprites):
    rows = play(sprites, 'RUSH', [(20, {}), (80, dict(right=True))])
    steady = rows[40:]
    ys = [r['pts']['pelvis'].imag for r in steady]
    assert max(ys) - min(ys) >= 1.5
    arm = [(r['pts']['lWrist'] - r['pts']['lShoulder']).real for r in steady]
    leg = [(r['pts']['lAnkle'] - r['pts']['lHip']).real for r in steady]
    mean_a, mean_l = sum(arm) / len(arm), sum(leg) / len(leg)
    assert sum((a - mean_a) * (b - mean_l) for a, b in zip(arm, leg)) < 0
    still = rows[10]['pts']
    moving = rows[30]['pts']
    tilt = lambda p: (p['shoulderMid'] - p['pelvis']).real
    assert tilt(moving) > tilt(still) + 2
    flex = []
    for side, frames in contacts(steady):
        p = [steady[i]['pts'] for i in frames]
        knee = [180 - abs(bend(q[side + 'Hip'], q[side + 'Knee'], q[side + 'Ankle'], 1)) for q in p]
        flex.append(max(knee) - min(knee))
    assert max(flex) >= 5


def test_start_shifts_weight_before_the_first_lift(sprites):
    rows = play(sprites, 'ZONE', [(30, {}), (30, dict(right=True))])
    start = next(i for i in range(1, len(rows)) if rows[i]['x'] != rows[i-1]['x'])
    lift = next(i for i in range(start, len(rows)) for s in 'lr' if touching(rows[i-1], s) and not touching(rows[i], s))
    assert lift - start >= 2
    shift = rows[lift-1]['pts']['pelvis'].real - rows[start-1]['pts']['pelvis'].real
    lean = lambda p: degrees(atan2((p['shoulderMid'] - p['pelvis']).real, -(p['shoulderMid'] - p['pelvis']).imag))
    assert shift >= 2 and lean(rows[lift-1]['pts']) - lean(rows[start-1]['pts']) >= 1


@pytest.mark.parametrize('character', ROSTER)
def test_stop_ends_with_a_settling_step(character, sprites):
    rows = play(sprites, character, [(20, {}), (60, dict(right=True)), (60, {})])
    stop = next(i for i in range(61, len(rows)) if rows[i]['x'] == rows[i-1]['x'])
    downs = [i for i in range(61, len(rows)) for s in 'lr' if touching(rows[i], s) and not touching(rows[i-1], s)]
    assert downs and abs(max(downs) - stop) <= 12


@pytest.mark.parametrize('character', ROSTER)
def test_turn_pivots_on_a_planted_foot_over_three_frames(character, sprites):
    rows = play(sprites, character, [(20, {}), (40, dict(right=True)), (40, dict(left=True))])
    turn = next(i for i in range(1, len(rows)) if rows[i]['right'] != rows[i-1]['right'])
    end = next(i for i in range(turn, len(rows)) if rows[i]['frame'].facing == -1)
    assert end - (turn - 1) >= 3
    assert all(0 < abs(rows[i]['frame'].facing) < 1 for i in range(turn, end))
    pivots = [s for s in 'lr' if all(touching(rows[i], s) for i in range(turn - 1, end + 1))]
    assert pivots
    s = pivots[0]
    assert max(abs(rows[i]['pts'][s + 'Ankle'] - rows[turn-1]['pts'][s + 'Ankle']) for i in range(turn - 1, end + 1)) <= 1


def test_attack_from_a_walk_keeps_the_rig_above_the_pelvis_and_steps(sprites):
    rows = play(sprites, 'RUSH', [(20, {}), (30, dict(right=True)), (1, dict(right=True, attack=True)), (40, {})])
    attack = [r for r in rows if r['state'] == FighterState.ATTACKING]
    assert attack
    checked = 0
    for r in attack:
        if r['frame'].blend:
            continue
        ref = pose_at(r['move'], r['phase'])
        p, f = r['pts'], r['frame'].facing
        for k in UPPER:
            d = p[k] - p['pelvis']
            assert abs(complex(d.real / (SCALE * f), d.imag / SCALE) - (ref[k] - ref['pelvis'])) <= .01
        checked += 1
    assert checked >= 10
    travel = attack[-1]['x'] - attack[0]['x']
    from characters import CharacterType, get_character_stats
    f = CONFIG.friction
    assert 0 < travel <= get_character_stats(CharacterType.RUSH).walk_speed * f / (1 - f) + 1
    first = rows.index(attack[0])
    lifts = sum(1 for i in range(first + 1, first + len(attack)) for s in 'lr'
                if touching(rows[i-1], s) and not touching(rows[i], s))
    assert lifts >= 1


@pytest.mark.parametrize('character', ROSTER)
def test_stop_inside_a_forward_tilt_plants_its_closing_step_on_time(character, sprites):
    rows = play(sprites, character, [(20, {}), (40, dict(right=True)), (1, dict(right=True, attack=True)), (70, {})])
    first = next(i for i, r in enumerate(rows) if r['state'] == FighterState.ATTACKING)
    assert rows[first + 1]['x'] > rows[first]['x']
    stop = next(i for i in range(first + 1, len(rows)) if rows[i]['x'] == rows[i-1]['x'])
    assert rows[stop - 1]['state'] == FighterState.ATTACKING
    downs = [i for i in range(first + 1, len(rows)) for s in 'lr' if touching(rows[i], s) and not touching(rows[i-1], s)]
    assert downs and abs(max(downs) - stop) <= 12
    assert touching(rows[-1], 'l') and touching(rows[-1], 'r')


def test_jump_and_landing_keep_natural_bends_and_replant(sprites):
    rows = play(sprites, 'FLEX', [(10, {}), (1, dict(jump=True)), (80, {})])
    assert any(not r['grounded'] for r in rows) and rows[-1]['grounded']
    for row in rows:
        p, f = row['pts'], row['frame'].facing
        for s in 'lr':
            assert bend(p[s + 'Hip'], p[s + 'Knee'], p[s + 'Ankle'], f) >= 0
    assert touching(rows[-1], 'l') and touching(rows[-1], 'r')


def test_animator_source_reproduces_ps3_frames(sprites):
    game = create_game('battlefield', 'RUSH', 'ZONE')
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    art = FighterArt(sprites, 'animator')
    ps3 = Animator(f)
    for t in range(60):
        f.input = InputState(right=10 <= t < 30, attack=t == 35)
        assert loop.step()
        a = art.sample(f, game.stage, 0)
        b = ps3.advance(sprites, game.stage, 0)
        assert (a.joints, a.facing, a.plant, a.move, a.blend) == (b.joints, b.facing, b.plant, b.move, b.blend)
    assert isinstance(art.players[0], Animator)
    default = FighterArt(sprites)
    default.sample(f, game.stage, 0)
    assert isinstance(default.players[0], Gait)


@pytest.mark.parametrize('argv,source,sprites_flag', [
    ([], None, None), (['--robots'], 'gait', None), (['--ps3-animator'], 'animator', None),
    (['--sprites'], None, True), (['--procedural'], None, False)])
def test_command_line_pose_source(monkeypatch, argv, source, sprites_flag):
    seen = {}

    class Stub:
        def __init__(self, **kw):
            seen.update(kw)

        def run(self, max_frames=0):
            pass

        def cleanup(self):
            pass

    monkeypatch.setattr(main, 'StickFighterGame', Stub)
    monkeypatch.setattr(sys, 'argv', ['main.py', '--quick', *argv])
    main.main()
    assert seen['pose_source'] == source and seen['use_sprites'] == sprites_flag


def test_gait_frames_meet_the_ground_line(sprites):
    art = FighterArt(sprites)
    for name in ROSTER:
        game = create_game('battlefield', name, name)
        for f in game.fighters:
            frame = art.sample(f, game.stage, 0)
            pts = project(frame.joints, frame.facing, 100, 160)
            assert max(max(pts[s + 'Ankle'].imag, pts[s + 'Toe'].imag) for s in 'lr') + SOLE == pytest.approx(160)
