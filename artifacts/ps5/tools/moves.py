"""PS5 walk-to-move measurements."""
import sys

from common import BASE, PIN, digest, folder, load, save
from match import SOURCE, characters, ge, sources
from trace_writer import row

ROLLS = ('ROLL_FORWARD', 'ROLL_BACKWARD')
SET_SPEED = ('SIDE_SPECIAL', *ROLLS)
AIR = {'NEUTRAL_AIR', 'FORWARD_AIR', 'BACK_AIR', 'UP_AIR', 'DOWN_AIR'}


# Prior art — SFF PS4 edges.py and SFF GameLoop (2026) walk setup and move entry.
# PS5 covers the whole character table, including smashes without an input binding.
def begin(loop, f, name, direction):
    horizontal = dict(left=direction < 0, right=direction > 0)
    f.input = ge.InputState()
    if name == 'ROLL_BACKWARD':
        loop._start_dodge(f, ge.DodgeType.ROLL_BACKWARD)
        return 'dodge state entry'
    if name.endswith('_SMASH'):
        f.current_attack = f.get_attack_data(ge.AttackType[name])
        f.state = ge.FighterState.ATTACKING
        f.attack_frame = 0
        return 'character attack state entry'
    if name == 'ROLL_FORWARD':
        f.input = ge.InputState(shield=True, **horizontal)
    else:
        special = name.endswith('_SPECIAL')
        keys = horizontal if name in ('FORWARD_TILT', 'SIDE_SPECIAL') else {}
        f.input = ge.InputState(attack=not special, special=special, up=name.startswith('UP_'),
                                down=name.startswith('DOWN_'), **keys)
    return 'input'


# Prior art — SFF GameLoop._update_normal (2026) and PS5 P1 (2026).
# PS5 independently computes expected carry and checks each full exception row against the pin.
def run(char, name, direction, duration, baseline):
    state = ge.create_game('battlefield', char, 'FLEX')
    loop = ge.GameLoop(state, headless=True)
    f, other = state.fighters
    f.position.x = 640.0
    other.position.x = 640.0 - direction * 380
    f.input = ge.InputState(left=direction < 0, right=direction > 0)
    assert loop.step() and f.grounded and f.state is ge.FighterState.WALKING
    assert f.velocity.x == direction * f.stats.walk_speed and f.facing_right == (direction > 0)
    walk = dict(vx=f.velocity.x, x=f.position.x, state=f.state.name, sha256=digest(row(state, 0)))
    entry = begin(loop, f, name, direction)
    manual = entry != 'input'
    samples = []
    entry_sha = digest(row(state, 0))
    for i in range(duration + int(not manual)):
        vx, x = f.velocity.x, f.position.x
        assert loop.step() and f.grounded and not state.hit_freeze_frames
        assert f.damage_percent == other.damage_percent == 0
        frame = i + int(manual)
        release = frame == duration
        if name in ROLLS:
            assert f.dodge_frames_remaining == duration - frame
            assert f.dodge_type.name == name and (f.state is ge.FighterState.DODGING) == (not release)
        else:
            assert f.attack_frame == frame
            if not release:
                assert f.current_attack.attack_type.name == name and f.current_attack.total_frames == duration
            else:
                assert f.current_attack is None
        if release:
            assert f.state is ge.FighterState.IDLE
        product = vx * ge.CONFIG.friction
        target = 0 if abs(product) < 0.1 else product
        if name == 'SIDE_SPECIAL':
            target = direction * f.stats.run_speed * 0.5
        elif name in ROLLS and not release:
            sign = -1 if name == 'ROLL_BACKWARD' else 1
            target = sign * direction * f.stats.run_speed * 0.8 if frame else vx
        dx = f.position.x - x
        error = abs(f.velocity.x - target)
        samples.append(dict(frame=frame, state=f.state.name, release=release, x=f.position.x, dx=dx,
                            grounded=f.grounded, previous_vx=vx, vx=f.velocity.x, expected_vx=target,
                            error=error, matches=error <= 1e-9 and abs(dx - f.velocity.x) <= 1e-9,
                            sha256=digest(row(state, i + 1))))
        f.input = ge.InputState()
    assert len(samples) >= duration and samples[-1]['release']
    travel = sum(abs(s['dx']) for s in samples[:duration])
    reference = baseline if baseline is not None else dict(samples=samples, walk=walk, entry_sha256=entry_sha,
                                                           travel_px=travel)
    assert walk == reference['walk'] and entry_sha == reference['entry_sha256']
    equal = sum(a['sha256'] == b['sha256'] for a, b in zip(samples, reference['samples'], strict=True))
    passed = all(s['matches'] for s in samples) and (name not in SET_SPEED or equal == len(samples))
    return dict(character=char, move=name, direction=direction, walk=walk, entry=entry, entry_sha256=entry_sha,
                duration=duration, before_travel_px=reference['travel_px'], travel_px=travel,
                locked_travel_px=sum(abs(s['dx']) for s in samples if not s['release']),
                release_dx=samples[-1]['dx'], set_speed=name in SET_SPEED, equal_pinned_rows=equal,
                first_bad_frame=next((s['frame'] for s in samples if not s['matches']), None),
                passed=passed, samples=samples)


def main(out):
    prior = {}
    if SOURCE != PIN:
        prior = {(r['character'], r['move'], r['direction']): r for r in load(BASE / 'p1_moves.json')['cases']}
        assert len(prior) == 104
    cases = []
    for char in characters.list_characters():
        attacks = characters.get_character_attacks(char)
        assert len(attacks) == 16 and AIR.issubset(a.name for a in attacks)
        moves = {a.name: d.total_frames for a, d in attacks.items() if a.name not in AIR}
        moves.update(dict.fromkeys(ROLLS, 30))
        for name, duration in moves.items():
            for direction in (-1, 1):
                key = char.name, name, direction
                r = run(*key, duration, prior[key] if prior else None)
                cases.append(r)
                print(*key, r['entry'], r['before_travel_px'], '->', r['travel_px'], 'px',
                      'PASS' if r['passed'] else 'RED', 'first failing frame', r['first_bad_frame'])
    assert len(cases) == 104 and len({(r['character'], r['move'], r['direction']) for r in cases}) == len(cases)
    counts = dict(total=len(cases), passed=sum(r['passed'] for r in cases),
                  decay=sum(r['passed'] and not r['set_speed'] for r in cases),
                  exceptions=sum(r['passed'] and r['set_speed'] for r in cases),
                  set_speed_rows=sum(len(r['samples']) for r in cases if r['set_speed']),
                  equal_set_speed_rows=sum(r['equal_pinned_rows'] for r in cases if r['set_speed']),
                  samples=sum(len(r['samples']) for r in cases),
                  matching_samples=sum(s['matches'] for r in cases for s in r['samples']))
    save(out / 'p1_moves.json', dict(sources=sources(), friction=ge.CONFIG.friction, tolerance=1e-9,
                                     interval='first duration steps from walking, release also checked',
                                     **counts, cases=cases))
    print('P1', 'baseline' if not prior else 'fixed', counts)
    if prior and counts['passed'] != len(cases):
        sys.exit(1)


if __name__ == '__main__':
    main(folder(sys.argv[1]))
