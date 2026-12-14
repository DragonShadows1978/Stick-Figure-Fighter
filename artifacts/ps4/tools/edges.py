"""PS4 F1 scripted Battlefield exits."""
import sys
from math import isclose

from common import BASE, folder, save
from match import fresh, ge, sources

NAMES = ('main', 'left', 'right', 'top')


# Prior art — SFF GameLoop and PS4 plan (2026), Ericson (2005) Real-Time Collision Detection,
# inclusive AABB intervals. PS4 adds last-touch, active tilt, gravity and pre-respawn samples.
# Unverified — lead to check "Ericson AABB interval overlap".
def walk(index, direction, moving):
    state = fresh()
    loop = ge.GameLoop(state, headless=True)
    fighter, other = state.fighters
    stage = state.stage
    platforms = [stage.main_platform, *stage.platforms]
    origin = platforms[index]
    edge = origin.x if direction < 0 else origin.x + origin.width
    start_y = origin.surface_y - ge.FOOT_OFFSET
    fighter.position = ge.Vector2(edge + direction * (fighter.hurtbox.width / 2 - 12 * fighter.stats.walk_speed),
                                  start_y)
    other.position = ge.Vector2(1000 if edge < 640 else 280, stage.main_platform.surface_y - ge.FOOT_OFFSET)
    current_attack = None
    blast = None
    original = state.is_in_blast_zone

    def snapshot(tick):
        box = fighter.get_hurtbox_aabb()
        x, y = fighter.position.to_tuple()
        over = [NAMES[i] for i, p in enumerate(platforms) if box.right >= p.x and box.left <= p.x + p.width]
        support = [NAMES[i] for i, p in enumerate(platforms)
                   if NAMES[i] in over and y == p.surface_y - ge.FOOT_OFFSET]
        attack = fighter.current_attack
        return dict(tick=tick, x=x, y=y, vx=fighter.velocity.x, vy=fighter.velocity.y,
                    grounded=fighter.grounded, state=fighter.state.name,
                    left=box.left, right=box.right, overlap=NAMES[index] in over, support=support,
                    move=attack.attack_type.name if attack else None, move_frame=fighter.attack_frame,
                    same_move=attack is not None and attack is current_attack,
                    active_hitboxes=len(fighter.active_hitboxes), stocks=fighter.stocks)

    def observe(pos):
        nonlocal blast
        result = original(pos)
        if result and pos is fighter.position:
            blast = snapshot(tick)
        return result

    state.is_in_blast_zone = observe
    samples = [snapshot(0)]
    exit_tick = None
    endpoint = None
    after_ko = None
    for tick in range(1, 91):
        launch = moving and tick == 8
        fighter.input = ge.InputState(left=direction < 0 and exit_tick is None,
                                      right=direction > 0 and exit_tick is None, attack=launch)
        loop.step()
        if launch:
            current_attack = fighter.current_attack
        sample = blast or snapshot(tick)
        samples.append(sample)
        if exit_tick is None and not sample['overlap']:
            exit_tick = tick
        if blast:
            after_ko = snapshot(tick)
            endpoint = 'blast'
            break
        if exit_tick is not None and sample['grounded'] and sample['support'] and sample['y'] > start_y:
            endpoint = sample['support'][0]
            break

    assert exit_tick is not None and exit_tick > 1
    last, first = samples[exit_tick - 1:exit_tick + 1]
    contact = last['right'] if direction < 0 else last['left']
    approach = all(s['grounded'] and NAMES[index] in s['support'] for s in samples[:exit_tick])
    crossed = contact == edge and not first['overlap'] and not first['grounded']
    air = samples[exit_tick + 1:] if endpoint == 'blast' else samples[exit_tick + 1:-1]
    gravity = bool(air)
    previous = first
    for s in air:
        vy = min(previous['vy'] + ge.CONFIG.gravity, ge.CONFIG.terminal_velocity)
        gravity &= (not s['grounded'] and s['y'] > previous['y'] and
                    isclose(s['vy'], vy) and isclose(s['y'], previous['y'] + vy))
        previous = s
    during = samples[exit_tick:] if endpoint == 'blast' else samples[exit_tick:-1]
    if moving:
        assert current_attack is not None
        active = [s for s in during if s['tick'] - 8 < current_attack.total_frames]
        motion = (last['same_move'] and last['move'] == 'FORWARD_TILT' and last['move_frame'] > 0
                  and first['active_hitboxes'] > 0 and bool(active)
                  and all(s['state'] == 'ATTACKING' and s['same_move'] and s['move_frame'] == s['tick'] - 8
                          for s in active)
                  and all(s['state'] == 'FALLING' for s in during[len(active):]))
    else:
        motion = last['state'] == 'WALKING' and bool(during) and all(s['state'] == 'FALLING' for s in during)
    end = samples[-1]
    finished = (after_ko['stocks'] == end['stocks'] - 1 if endpoint == 'blast' else
                endpoint is not None and end['grounded'] and end['vy'] == 0 and end['y'] > start_y)
    checks = dict(approach=approach, crossed=crossed, motion=motion, gravity=gravity, finished=finished)
    return dict(platform=NAMES[index], side='left' if direction < 0 else 'right', edge=edge,
                case='tilt' if moving else 'walk', exit_tick=exit_tick, endpoint=endpoint, end_tick=end['tick'],
                passed=all(checks.values()), checks=checks, samples=samples, after_ko=after_ko)


def edges(out):
    cases = [walk(i, d, m) for i in range(4) for d in (-1, 1) for m in (False, True)]
    count = sum(case['passed'] for case in cases)
    save(out / 'f1_edges.json', dict(sources=sources(), passed=count, total=len(cases), cases=cases))
    for c in cases:
        a = c['samples'][c['exit_tick']]
        print(c['platform'], c['side'], c['case'], 'exit', c['exit_tick'], a['x'], a['y'],
              'grounded', a['grounded'], a['state'], a['move'], 'end', c['endpoint'], c['end_tick'],
              'PASS' if c['passed'] else 'RED')
    print('F1', 'PASS' if count == 16 else 'RED', count, 'of', len(cases))
    if out == BASE:
        assert count == 0 and all(all(s['grounded'] and s['y'] == c['samples'][0]['y']
                                      for s in c['samples']) for c in cases)
    elif count != 16:
        sys.exit(1)


if __name__ == '__main__':
    edges(folder(sys.argv[1]))
