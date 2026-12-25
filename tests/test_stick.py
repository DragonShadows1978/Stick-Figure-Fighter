"""The stick figures: proportions, planted feet, smooth motion, and every move having an animation."""
import math
import random

import pytest

from characters import get_character_attacks, get_character_by_name
from engine import FOOT_OFFSET, FighterState, GameLoop, InputState
from match_setup import create_game
from stick import Performer, StickAnimator, build_for, moves

CHARS = ("RUSH", "ZONE", "GRAB", "FLEX")
JOINTS = ("head", "neck", "hip", "back_elbow", "back_hand", "front_elbow", "front_hand",
          "back_knee", "back_foot", "front_knee", "front_foot")
FEET = ("back_foot", "front_foot")


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def match(p1="RUSH", p2="FLEX", stage="final_destination"):
    game = create_game(stage, p1, p2, stock_count=9)
    return game, GameLoop(game, headless=True), StickAnimator()


def fight(p1, p2, frames=700, seed=1):
    """A messy random fight: yields (game, skeletons) every frame."""
    game, loop, anim = match(p1, p2, "battlefield")
    rng = random.Random(seed)
    held = [InputState(), InputState()]
    for t in range(frames):
        for i, f in enumerate(game.fighters):
            if rng.random() < 0.12:
                d = rng.choice((-1, 0, 1, 1 if game.fighters[1 - i].position.x > f.position.x else -1))
                held[i] = InputState(left=d < 0, right=d > 0, up=rng.random() < .15, down=rng.random() < .15,
                                     attack=rng.random() < .4, special=rng.random() < .2,
                                     jump=rng.random() < .25, shield=rng.random() < .15)
            f.input = held[i]
        loop.step()
        yield game, anim.skeletons(game)


@pytest.mark.parametrize("char", CHARS)
def test_walking_keeps_a_foot_planted(char):
    game, loop, anim = match(char)
    f = game.fighters[0]
    last, moving, planted = None, 0, 0
    for t in range(150):
        f.input = InputState(right=20 <= t < 110)
        loop.step()
        sk = anim.skeletons(game)[0]
        if last and abs(f.position.x - last[1]) > 0.05:
            moving += 1
            planted += any(dist(getattr(sk, k), getattr(last[0], k)) <= 1.0 for k in FEET)
        last = sk, f.position.x
    assert moving > 80
    assert planted >= 0.95 * moving


@pytest.mark.parametrize("char", CHARS)
def test_walk_cycle_has_steps_and_bob(char):
    game, loop, anim = match(char)
    f = game.fighters[0]
    hips, lead = [], []
    for t in range(110):
        f.input = InputState(right=True)
        loop.step()
        sk = anim.skeletons(game)[0]
        if t > 30:
            hips.append(sk.hip[1])
            lead.append(sk.front_foot[0] > sk.back_foot[0])
    assert 3 < max(hips) - min(hips) < 14
    assert sum(a != b for a, b in zip(lead, lead[1:])) >= 3         # the legs keep passing each other


def test_turning_takes_at_least_three_frames():
    game, loop, anim = match("RUSH")
    f = game.fighters[0]
    widths = []
    for t in range(60):
        f.input = InputState(right=t < 30, left=t >= 30)
        loop.step()
        sk = anim.skeletons(game)[0]
        widths.append(sk.facing * sk.depth)
    flip = next(i for i in range(30, 60) if widths[i] < 0)
    assert widths[flip - 1] < 1 and widths[flip] > -1.01
    assert sum(1 for w in widths[30:45] if abs(w) < 0.99) >= 2      # caught part-way round


@pytest.mark.parametrize("pair", (("RUSH", "GRAB"), ("ZONE", "FLEX")))
def test_limbs_keep_their_length_and_stay_above_the_floor(pair):
    for game, sks in fight(*pair):
        for f in game.fighters:
            sk, b = sks[f.player_id], build_for(f.stats.name)
            assert all(math.isfinite(c) for k in JOINTS for c in getattr(sk, k))
            for side in ("back", "front"):
                elbow, hand = getattr(sk, side + "_elbow"), getattr(sk, side + "_hand")
                knee, foot = getattr(sk, side + "_knee"), getattr(sk, side + "_foot")
                assert dist(sk.neck, elbow) + dist(elbow, hand) < (b.upper_arm + b.forearm) * 1.45 + b.line
                assert dist(sk.hip, knee) + dist(knee, foot) < (b.thigh + b.shin) * 1.35 + 1
            assert dist(sk.head, sk.neck) < sk.head_r * 1.1
            if f.grounded:
                floor = f.position.y + FOOT_OFFSET
                assert max(getattr(sk, k)[1] for k in JOINTS) + sk.line / 2 < floor + 4


@pytest.mark.parametrize("pair", (("RUSH", "ZONE"), ("GRAB", "FLEX")))
def test_nothing_pops_outside_attacks(pair):
    """Relative to the body or to the ground, a joint never teleports between frames."""
    calm = (FighterState.IDLE, FighterState.WALKING, FighterState.LANDING, FighterState.FALLING,
            FighterState.SHIELDING)
    last = {}
    for game, sks in fight(*pair, seed=5):
        for f in game.fighters:
            sk, prev = sks[f.player_id], last.get(f.player_id)
            if prev and f.state in calm and prev[3] in calm and prev[4] == f.stocks and sk.facing == prev[0].facing:
                dx, dy = f.position.x - prev[1], f.position.y - prev[2]
                if abs(dx) < 40 and abs(dy) < 40:
                    for k in JOINTS:
                        a, b = getattr(prev[0], k), getattr(sk, k)
                        jump = min(dist(a, b), math.hypot(b[0] - a[0] - dx, b[1] - a[1] - dy))
                        assert jump < 52, (k, f.stats.name, f.state, jump)
            last[f.player_id] = sk, f.position.x, f.position.y, f.state, f.stocks


def test_flipping_direction_every_frame_stays_in_one_piece():
    game, loop, anim = match("ZONE")
    f = game.fighters[0]
    for t in range(120):
        f.input = InputState(right=t % 2 == 0, left=t % 2 == 1)
        loop.step()
        sk = anim.skeletons(game)[0]
        assert abs(sk.hip[0] - f.position.x) < 40
        assert 25 < f.position.y + FOOT_OFFSET - sk.hip[1] < 80


@pytest.mark.parametrize("char", CHARS)
def test_every_attack_has_its_own_animation(char):
    attacks = get_character_attacks(get_character_by_name(char))
    seen = {}
    for kind in attacks:
        clip = moves.clip_for(char, kind)
        assert clip is moves.M[char][kind]
        seen.setdefault(id(clip), []).append(kind.name)
    # smash attacks may share the tilt's swing; nothing else shares
    assert all(len({n.replace("SMASH", "TILT") for n in names}) == 1 for names in seen.values()), seen


def test_pause_and_hit_freeze_hold_the_pose():
    game, loop, anim = match()
    for t in range(12):
        game.fighters[0].input = InputState(right=True)
        loop.step()
        before = anim.skeletons(game)[0]
    game.paused = True
    for _ in range(5):
        assert anim.skeletons(game)[0].front_hand == before.front_hand
    game.paused = False
    game.hit_freeze_frames = 6
    game.fighters[1].state = FighterState.HITSTUN
    xs = []
    for i in range(6):
        game.hit_freeze_frames = 6 - i
        xs.append(anim.skeletons(game)[1].head[0])
    assert max(abs(a - b) for a, b in zip(xs, xs[1:])) <= 3.01


@pytest.mark.parametrize("char", CHARS)
@pytest.mark.parametrize("pose", ("idle", "attack", "victory", "defeat", "guard"))
def test_menu_performers_stand_on_the_line(char, pose):
    actor = Performer(char)
    seen = set()
    for t in range(150):
        sk = actor.skeleton(pose, t, 1)
        assert actor.skeleton(pose, t, 1) is sk                     # same frame, same pose
        assert abs(sk.hip[0]) < 60
        low = max(getattr(sk, k)[1] for k in JOINTS) + sk.line / 2
        assert low < 4
        seen.add(tuple(round(c) for c in sk.front_hand))
    assert len(seen) > 1                                            # they never freeze


def test_characters_do_not_share_a_silhouette():
    stances = {c: tuple(round(x) for x in moves.style_for(c).stance) for c in CHARS}
    assert len(set(stances.values())) == len(CHARS)
    assert {c: build_for(c).hollow for c in CHARS} == {"RUSH": False, "ZONE": True, "GRAB": False, "FLEX": True}


def test_theme_flash_fades_instead_of_strobing():
    from types import SimpleNamespace
    from themes.base import Theme
    theme = SimpleNamespace(_flash={}, fx=SimpleNamespace(frame=0), character_color=lambda f: (200, 80, 80))
    f = SimpleNamespace(player_id=0, _damage_flash_frames=8, super_armor_active=False, counter_active=False,
                        reflector_active=False, state=FighterState.HITSTUN, invincible_frames=0)
    levels = [0.0] + [Theme.look_for(theme, f).flash for _ in range(20)]
    assert max(levels) == 1.0 and levels[-1] == 0.0
    assert max(abs(a - b) for a, b in zip(levels, levels[1:])) <= 0.2501
