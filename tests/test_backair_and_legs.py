"""Back-airs come out and hit behind you; legs can be hit, and low attacks stay low enough to jump."""
import pytest

from engine import (FOOT_OFFSET, AttackType, FighterState, GameLoop, InputState,
                    default_attack)
from match_setup import create_game
from training_mode import CPUBehavior, CPUController

CHARS = ("RUSH", "ZONE", "GRAB", "FLEX")
LOW = ("DOWN_TILT", "DOWN_SMASH")


def arena(p1="RUSH", p2="FLEX", gap=300.0):
    game = create_game("final_destination", p1, p2, stock_count=3)
    a, b = game.fighters
    a.position.x, b.position.x = 640.0, 640.0 + gap
    loop = GameLoop(game, headless=True)
    for _ in range(3):
        loop.step()
    return game, loop, a, b


def hop(loop, f, **held):
    """Jump, then hold a direction for a while in the air."""
    f.input = InputState(jump=True)
    loop.step()
    for _ in range(8):
        f.input = InputState(**held)
        loop.step()
    assert not f.grounded


def swing(loop, f, frames=45, **held):
    f.input = InputState(attack=True, **held)
    loop.step()
    move = f.current_attack
    for _ in range(frames):
        f.input = InputState()
        loop.step()
    return move


# ------------------------------------------------------------------ back-air

@pytest.mark.parametrize("char", CHARS)
@pytest.mark.parametrize("right", (True, False))
def test_holding_back_in_the_air_gives_a_back_air(char, right):
    game, loop, f, _ = arena(char)
    f.facing_right = right
    back = {"left": right, "right": not right}
    hop(loop, f, **back)
    assert f.facing_right is right                      # drifting back does not turn you round
    assert (f.velocity.x < 0) is right                  # but you do drift back
    f.input = InputState(attack=True, **back)
    loop.step()
    assert f.current_attack.attack_type is AttackType.BACK_AIR


def test_holding_forward_in_the_air_still_gives_a_forward_air():
    game, loop, f, _ = arena()
    hop(loop, f, right=True)
    f.input = InputState(attack=True, right=True)
    loop.step()
    assert f.current_attack.attack_type is AttackType.FORWARD_AIR


def test_you_can_still_turn_on_the_ground_as_you_jump_and_with_a_side_special():
    game, loop, f, _ = arena()
    f.input = InputState(left=True)
    loop.step()
    assert not f.facing_right
    f.input = InputState(right=True, jump=True)
    loop.step()
    assert not f.grounded and f.facing_right
    f.input = InputState(left=True, special=True)
    loop.step()
    assert not f.facing_right


@pytest.mark.parametrize("char", CHARS)
@pytest.mark.parametrize("gap", (-45.0, -70.0))
def test_back_air_hits_someone_behind_and_knocks_them_away(char, gap):
    game, loop, a, b = arena(char, "FLEX", gap=gap)
    hop(loop, a)
    b.grounded, b.position.x, b.position.y = False, a.position.x + gap, a.position.y
    b.velocity.x, b.velocity.y = a.velocity.x, a.velocity.y
    b.can_double_jump = False
    assert swing(loop, a, frames=16, left=True).attack_type is AttackType.BACK_AIR
    assert b.damage_percent > 0
    assert b.velocity.x < 0


@pytest.mark.parametrize("char", CHARS)
def test_back_air_does_not_hit_someone_in_front(char):
    game, loop, a, b = arena(char, "FLEX")
    hop(loop, a)
    b.grounded, b.position.x, b.position.y = False, a.position.x + 45, a.position.y
    b.velocity.x, b.velocity.y = a.velocity.x, a.velocity.y
    swing(loop, a, frames=14, left=True)
    assert b.damage_percent == 0


def test_default_back_air_reaches_and_launches_backwards():
    box = default_attack(AttackType.BACK_AIR).hitboxes[0]
    assert box.offset.x + box.width <= -20 and 90 < box.angle < 180


def test_training_dummy_does_not_drift_while_it_waits_to_turn():
    game, loop, a, b = arena(gap=200)
    b.facing_right, b.grounded = True, False            # airborne, looking the wrong way
    cpu = CPUController()
    cpu.enable(CPUBehavior.STAND)
    assert not any(cpu.update(b, a, 1).values())
    b.grounded = True
    assert cpu.update(b, a, 2)["left"]


# ------------------------------------------------------------------ legs

@pytest.mark.parametrize("char", CHARS)
def test_hurtbox_reaches_from_head_to_feet(char):
    game, loop, f, _ = arena(char)
    box = f.get_hurtbox_aabb()
    assert box.y + box.height == f.feet_y
    assert box.y == f.position.y - f.stats.height       # the top has not moved
    assert box.width == f.stats.width


def test_a_hit_at_shin_height_connects():
    game, loop, a, b = arena(gap=40)
    b.grounded, b.position.y = False, a.position.y - 80     # only their legs are level with the jab
    b.velocity.y, a.input = -0.6, InputState(attack=True)
    loop.step()
    for _ in range(5):
        b.position.y, b.velocity.y = a.position.y - 80, 0.0
        a.input = InputState()
        loop.step()
    assert a.current_attack.attack_type is AttackType.JAB
    assert b.damage_percent > 0


def low_boxes():
    for char in CHARS:
        f = create_game("final_destination", char, "FLEX").fighters[0]
        for slot in LOW:
            for i, box in enumerate(f.stats.moveset[AttackType[slot]].hitboxes):
                yield pytest.param(box, id=f"{char}-{slot}-{i}")
    yield pytest.param(create_game("final_destination", "GRAB", "FLEX").fighters[0].stats.moveset[
        AttackType.DOWN_SPECIAL].hitboxes[0], id="GRAB-ground-pound")
    yield pytest.param(create_game("final_destination", "ZONE", "FLEX").fighters[0].stats.moveset[
        AttackType.DOWN_SPECIAL].hitboxes[0], id="ZONE-trap")
    yield pytest.param(default_attack(AttackType.DOWN_TILT).hitboxes[0], id="default-DOWN_TILT")


@pytest.mark.parametrize("box", list(low_boxes()))
def test_low_attacks_sit_on_the_floor(box):
    assert box.offset.y + box.height == FOOT_OFFSET


@pytest.mark.parametrize("char", CHARS)
@pytest.mark.parametrize("height,hits", ((0, True), (32, False)))
def test_a_sweep_hits_standing_legs_and_can_be_jumped(char, height, hits):
    game, loop, a, b = arena(char, "FLEX", gap=50)
    a.input = InputState(down=True, attack=True)
    for _ in range(16):
        if height:
            b.grounded, b.position.y, b.velocity.y = False, a.position.y - height, 0.0
            b.state = FighterState.FALLING
        loop.step()
        a.input = InputState()
    assert (b.damage_percent > 0) is hits
