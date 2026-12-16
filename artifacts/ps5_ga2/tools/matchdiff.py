"""PS5_G_A2 exploratory: where the headless seeded match's W2 contacts and unplanted travel differ from PS5_I's record."""
import json
import sys
from pathlib import Path

from gaitkit import contacts, load_rows, planted_index, w2
from fastcheck import match
from sprite_system import SpriteSystem

ROOT = Path(__file__).resolve().parents[3]


def unplanted(track):
    found = contacts(track)
    held = planted_index(track, found)
    out = []
    for i in range(1, len(track)):
        a, b = track[i-1], track[i]
        if not (a['grounded'] and b['grounded']):
            continue
        step = abs(b['joints']['pelvis'].real - a['joints']['pelvis'].real)
        if step and not (held[i-1] & held[i]):
            out.append((b['tick'], b['state'], b['move'], round(step, 2)))
    return found, out


def main(player):
    new = match(SpriteSystem())[player]
    import fighter_gait
    keep = fighter_gait.ATTACKS
    fighter_gait.ATTACKS = ()
    old = match(SpriteSystem())[player]
    fighter_gait.ATTACKS = keep
    fo, uo = unplanted(old)
    fn, un = unplanted(new)
    so = {(c['side'], c['start_tick']) for c in fo}
    sn = {(c['side'], c['start_tick']) for c in fn}
    print('contacts old', len(fo), 'new', len(fn), 'only old', len(so - sn), 'only new', len(sn - so))
    print('only new starts', sorted(t for _, t in sn - so))
    print('unplanted old', uo[:40])
    print('unplanted new', un[:60])
    print('W2 new', {k: v for k, v in w2(new).items() if k in ('unplanted_by_state', 'planted_share', 'max_drift_px')})


if __name__ == '__main__':
    main(int(sys.argv[1]))
