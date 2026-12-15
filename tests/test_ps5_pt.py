"""Grounded attack momentum."""
import pytest

from characters import CharacterType
from game_engine import AttackType, CONFIG, DodgeType, FighterState, GameLoop, InputState, create_game


# Prior art — SFF PS4 edge tests (2026), pytest (2024) parametrize.
# PS5 pairs signed walking inputs with the real state machine. Unverified — lead to check "pytest parametrize".
def walking(char, sign):
    game = create_game('battlefield', char.name, 'FLEX')
    loop = GameLoop(game, headless=True)
    f, other = game.fighters
    f.position.x, other.position.x = 640, 640 - sign * 380
    f.input = InputState(right=sign > 0, left=sign < 0)
    assert loop.step() and f.grounded and f.state is FighterState.WALKING
    assert f.velocity.x == sign * f.stats.walk_speed
    return loop, f


# Prior art — SFF PS5 plan (2026) per-tick friction, GameLoop._update_normal (2026) cutoff.
def decay_step(loop, f):
    x = f.position.x
    expected = f.velocity.x * CONFIG.friction
    if abs(expected) < 0.1:
        expected = 0
    assert loop.step() and f.grounded
    assert f.velocity.x == pytest.approx(expected, abs=1e-9)
    assert f.position.x - x == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize('char', list(CharacterType))
@pytest.mark.parametrize('sign', [-1, 1])
@pytest.mark.parametrize('move', [
    AttackType.JAB, AttackType.FORWARD_TILT, AttackType.UP_TILT, AttackType.DOWN_TILT,
    AttackType.NEUTRAL_SPECIAL, AttackType.UP_SPECIAL, AttackType.DOWN_SPECIAL,
])
def test_walk_into_move(char, sign, move):
    loop, f = walking(char, sign)
    attack = f.get_attack_data(move)
    special = move.name.endswith('_SPECIAL')
    f.input = InputState(attack=not special, special=special, up=move.name.startswith('UP_'),
                         down=move.name.startswith('DOWN_'), right=move is AttackType.FORWARD_TILT and sign > 0,
                         left=move is AttackType.FORWARD_TILT and sign < 0)
    for frame in range(attack.total_frames):
        decay_step(loop, f)
        assert f.current_attack is attack and f.attack_frame == frame
        f.input = InputState(left=sign > 0, right=sign < 0)
    decay_step(loop, f)
    assert f.state is FighterState.IDLE and f.current_attack is None


@pytest.mark.parametrize('char', list(CharacterType))
@pytest.mark.parametrize('sign', [-1, 1])
def test_smash_data_in_attack_state(char, sign):
    for move in (AttackType.FORWARD_SMASH, AttackType.UP_SMASH, AttackType.DOWN_SMASH):
        loop, f = walking(char, sign)
        attack = f.get_attack_data(move)
        f.input = InputState()
        f.state = FighterState.ATTACKING
        f.current_attack = attack
        for frame in range(1, attack.total_frames + 1):
            decay_step(loop, f)
            assert f.attack_frame == frame
        assert f.current_attack is None and f.velocity.x == 0


@pytest.mark.parametrize('char', list(CharacterType))
@pytest.mark.parametrize('sign', [-1, 1])
def test_explicit_ground_speeds(char, sign):
    loop, f = walking(char, sign)
    f.input = InputState(special=True, right=sign > 0, left=sign < 0)
    move = f.get_attack_data(AttackType.SIDE_SPECIAL)
    for frame in range(move.total_frames):
        assert loop.step() and f.current_attack is move and f.attack_frame == frame
        assert f.grounded and f.velocity.x == sign * f.stats.run_speed * 0.5
        f.input = InputState()
    for kind, direction in ((DodgeType.ROLL_FORWARD, sign), (DodgeType.ROLL_BACKWARD, -sign)):
        loop, f = walking(char, sign)
        f.input = InputState()
        loop._start_dodge(f, kind)
        for tick in range(1, 30):
            assert loop.step() and f.grounded and f.dodge_frames_remaining == 30 - tick
            assert f.velocity.x == direction * f.stats.run_speed * 0.8


@pytest.mark.parametrize('sign', [-1, 1])
def test_cutoff_and_directional_entry(sign):
    loop, f = walking(CharacterType.RUSH, sign)
    f.input = InputState()
    assert loop.step() and f.velocity.x == sign * f.stats.walk_speed * CONFIG.friction
    f.input = InputState(attack=True, right=sign < 0, left=sign > 0)
    decay_step(loop, f)
    assert f.facing_right == (sign < 0) and f.velocity.x * sign > 0
    f.velocity.x = sign * 0.1 / CONFIG.friction
    decay_step(loop, f)
    assert f.velocity.x == sign * 0.1
    decay_step(loop, f)
    assert f.velocity.x == 0


def test_freeze_does_not_consume_momentum():
    loop, f = walking(CharacterType.FLEX, 1)
    f.input = InputState(attack=True)
    decay_step(loop, f)
    x, vx = f.position.x, f.velocity.x
    loop.state.hit_freeze_frames = 2
    for _ in range(2):
        assert loop.step() and f.position.x == x and f.velocity.x == vx and f.attack_frame == 0
    decay_step(loop, f)
    assert f.attack_frame == 1


def test_air_attack_switches_friction_only_after_contact():
    loop, f = walking(CharacterType.ZONE, 1)
    f.input = InputState(jump=True, right=True)
    assert loop.step() and not f.grounded
    f.input = InputState()
    for _ in range(60):
        if f.velocity.y > 0 and f.position.y >= 490:
            break
        assert loop.step() and not f.grounded
    f.input = InputState(attack=True, right=True)
    assert loop.step() and not f.grounded
    assert f.current_attack.attack_type is AttackType.FORWARD_AIR
    f.input = InputState()
    for _ in range(10):
        vx = f.velocity.x
        assert loop.step()
        assert f.velocity.x == pytest.approx(vx * CONFIG.air_friction, abs=1e-9)
        if f.grounded:
            break
    assert f.grounded and f.current_attack is not None and f.velocity.x > 0.1
    decay_step(loop, f)
