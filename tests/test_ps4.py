"""PS4 platform contact and initial placement."""
import pytest

from game_engine import CONFIG, FOOT_OFFSET, FighterState, GameLoop, InputState, Vector2, create_game


# Prior art — SFF PS4 plan, GameLoop and test_ps3.py (2026), pytest project (2024).
# PS4 covers the existing stages, character widths, action clocks and KO path.
# Unverified — lead to check "pytest parametrize".
@pytest.mark.parametrize('stage', ['battlefield', 'final_destination'])
def test_start_and_airborne_respawn(stage):
    game = create_game(stage, 'RUSH', 'ZONE')
    loop = GameLoop(game, headless=True)
    floor = game.stage.main_platform.get_aabb()
    for f in game.fighters:
        assert f.grounded and f.state is FighterState.IDLE
        assert floor.left <= f.position.x <= floor.right
        assert f.position.y == floor.top - FOOT_OFFSET == 510
    f = game.fighters[1]
    f.position.y = game.stage.blast_zones['bottom'] + 1
    loop.step()
    assert f.stocks == 2 and not f.grounded and f.state is FighterState.FALLING
    assert f.position == Vector2(game.stage.spawn_points[1].x, 500)


@pytest.mark.parametrize('platform', range(4))
@pytest.mark.parametrize('direction', [-1, 1])
@pytest.mark.parametrize('attack', [False, True])
def test_walk_and_move_lose_contact_on_first_clear_tick(platform, direction, attack):
    game = create_game('battlefield', 'RUSH', 'ZONE')
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    p = [game.stage.main_platform, *game.stage.platforms][platform].get_aabb()
    boundary = (p.left if direction < 0 else p.right) + direction * f.hurtbox.width / 2
    f.position = Vector2(boundary - direction * f.stats.walk_speed, p.top - FOOT_OFFSET)
    f.input = InputState(left=direction < 0, right=direction > 0, attack=attack)
    loop.step()
    assert f.grounded and f.position.x == boundary
    move = f.current_attack
    assert f.state is (FighterState.ATTACKING if attack else FighterState.WALKING)
    f.input = InputState()
    loop.step()
    assert not f.grounded and (f.position.x - boundary) * direction > 0
    if attack:
        assert move is not None and f.current_attack is move and f.attack_frame == 1
        assert f.state is FighterState.ATTACKING
    else:
        assert f.state is FighterState.FALLING
    y = f.position.y
    loop.step()
    assert f.position.y == pytest.approx(y + CONFIG.gravity) and f.velocity.y == CONFIG.gravity
    if attack:
        assert f.current_attack is move and f.attack_frame == 2


# Prior art — Ericson (2005) AABB contact and SFF character widths (2026).
# PS4 checks partial contact, inclusive endpoints and separation for every roster width.
# Unverified — lead to check "Ericson AABB interval overlap".
@pytest.mark.parametrize('name', ['RUSH', 'ZONE', 'GRAB', 'FLEX'])
@pytest.mark.parametrize('direction', [-1, 1])
def test_support_matches_landing_for_character_width(name, direction):
    game = create_game('battlefield', name, 'RUSH')
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    floor = game.stage.main_platform
    edge = floor.x if direction < 0 else floor.x + floor.width
    boundary = edge + direction * f.stats.width / 2
    f.grounded = False
    f.state = FighterState.FALLING
    f.position = Vector2(boundary, floor.contact_zone_y - FOOT_OFFSET - 1)
    f.velocity.y = 1
    loop.step()
    assert f.grounded and f.position.y == floor.y - FOOT_OFFSET
    assert f.state is FighterState.LANDING
    f.state = FighterState.IDLE
    for offset in (-1, 0):
        f.position.x = boundary + direction * offset
        loop.step()
        assert f.grounded and f.state is FighterState.IDLE
    f.velocity.x = direction
    loop.step()
    assert not f.grounded and f.state is FighterState.FALLING


def test_soft_platform_support_depends_on_height_and_span():
    game = create_game()
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    f.position = Vector2(400, 380)
    loop.step()
    assert f.grounded and f.position.y == 380
    f.position.x = 640
    loop.step()
    assert not f.grounded and f.state is FighterState.FALLING
    for _ in range(50):
        loop.step()
        if f.grounded:
            break
    assert f.grounded and f.state is FighterState.LANDING
    assert f.position.y == 510 and f.velocity.y == 0


def test_wrong_height_is_not_support():
    game = create_game()
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    f.position.y = 500
    loop.step()
    assert not f.grounded and f.state is FighterState.FALLING
    loop.step()
    assert f.position.y > 500


def test_jump_can_pass_through_and_land_on_soft_platform():
    game = create_game('battlefield', 'RUSH', 'ZONE')
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    f.position.x = 400
    f.input = InputState(jump=True)
    loop.step()
    assert not f.grounded and f.state is FighterState.JUMPING
    assert f.velocity.y == pytest.approx(-f.stats.jump_force + CONFIG.gravity)
    f.input = InputState()
    apex = f.position.y
    for _ in range(90):
        loop.step()
        apex = min(apex, f.position.y)
        if f.grounded:
            break
    assert apex < 380
    assert f.grounded and f.position.y == 380 and f.can_double_jump


# Prior art — SFF GameLoop (2026) special, roll and soft landing paths.
# PS4 pairs support loss with continuing timers and checks airborne down input.
@pytest.mark.parametrize('roll', [False, True])
def test_move_clock_continues_in_air(roll):
    game = create_game('battlefield', 'RUSH', 'ZONE')
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    edge = game.stage.main_platform.get_aabb().right
    f.position.x = edge + f.hurtbox.width / 2 - f.stats.walk_speed
    f.input = InputState(right=True, special=not roll, shield=roll)
    loop.step()
    move, frames = f.current_attack, f.dodge_frames_remaining
    assert f.grounded and f.get_hurtbox_aabb().left == edge
    f.input = InputState()
    for tick in range(1, 5):
        loop.step()
        assert not f.grounded
        if roll:
            assert f.state is FighterState.DODGING and f.dodge_frames_remaining == frames - tick
        else:
            assert f.state is FighterState.SPECIAL and f.current_attack is move
            assert move is not None and f.attack_frame == tick


def test_already_airborne_down_input_still_bypasses_soft_surface():
    game = create_game()
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    f.position = Vector2(400, 412)
    f.grounded = False
    f.state = FighterState.FALLING
    f.velocity.y = 2
    f.input = InputState(down=True)
    loop.step()
    assert f.position.y > 420 and not f.grounded
    for _ in range(20):
        loop.step()
        if f.grounded:
            break
    assert f.grounded and f.position.y == 510


def test_holding_down_drops_through_a_soft_platform_but_not_the_floor():
    game = create_game()
    loop = GameLoop(game, headless=True)
    f = game.fighters[0]
    f.position = Vector2(400, 380)
    f.input = InputState(down=True)
    loop.step()
    assert not f.grounded and f.state is FighterState.FALLING
    for _ in range(60):
        loop.step()
    assert f.grounded and f.position.y == 510
