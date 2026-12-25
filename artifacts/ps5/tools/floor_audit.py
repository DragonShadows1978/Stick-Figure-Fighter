"""PS5 boundary parity for the movement dispatch change."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from common import CHARACTERS, PIN, ROOT, canonical, digest

source = {'live': ROOT, 'pin': PIN}[sys.argv[1]]
sys.path.insert(0, str(source))
import game_engine as ge
import characters

assert all(Path(m.__file__).resolve().parent == source for m in (ge, characters))


# Prior art — SFF PS4 test_ps4.py (2026) inclusive edges and partial support, McKeeman (1998) differential testing.
# PS5 pairs velocities, landing heights and states. Unverified — lead to check "McKeeman Differential Testing for Software".
def measure():
    sequence = sha256()
    counts = Counter()
    states = ('IDLE', 'FALLING', 'LANDING', 'WALKING', 'RUNNING', 'ATTACKING', 'SPECIAL', 'DODGING', 'HITSTUN')
    for stage, char in product(('battlefield', 'final_destination'), CHARACTERS):
        game = ge.create_game(stage, char, 'FLEX')
        loop = ge.GameLoop(game, headless=True)
        f = game.fighters[0]
        landed = []
        loop.on_land = lambda player, x, y: landed.append((player.player_id, x, y))
        for p in (game.stage.main_platform, *game.stage.platforms):
            left = p.x - f.hurtbox.offset.x - f.hurtbox.width
            right = p.x + p.width - f.hurtbox.offset.x
            xs = (left - .25, left, left + .25, (left + right) / 2, right - .25, right, right + .25)
            ys = (p.standing_y - .1, p.standing_y, p.standing_y + .1, p.contact_zone_y - 1,
                  p.contact_zone_y, p.contact_zone_y + 1)
            for x, y, vy, grounded, down, state in product(xs, ys, (-2., 0., .5, 1., 18.),
                                                          (False, True), (False, True), states):
                landed.clear()
                f.position = ge.Vector2(x, y)
                f.velocity = ge.Vector2(2.8, vy)
                f.grounded = grounded
                f.state = ge.FighterState[state]
                f.state_frame = 6
                f.can_double_jump = False
                f.input.down = down
                loop._handle_platform_collision(f)
                counts['cases'] += 1
                counts['landings'] += len(landed)
                counts['grounded'] += int(f.grounded)
                counts['departures'] += int(grounded and not f.grounded)
                record = [stage, char, p.x, p.y, x, y, vy, grounded, down, state, f.position.to_tuple(),
                          f.velocity.to_tuple(), f.state.name, f.state_frame, f.grounded, f.can_double_jump, landed]
                sequence.update(canonical(record) + b'\n')
    print('module', digest(Path(ge.__file__).read_bytes()))
    print('counts', dict(counts))
    print('SHA256', sequence.hexdigest())


measure()
