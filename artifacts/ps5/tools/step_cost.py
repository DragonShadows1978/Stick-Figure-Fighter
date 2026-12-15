"""PS5 headless movement timings."""
import cProfile
import os
from pathlib import Path
import pstats
import random
import sys
from time import perf_counter, process_time

from common import BASE, PS5, ROOT, digest

source = {'pin': BASE / 'pin_2ac8a88', 'first': PS5 / 'iteration1', 'live': ROOT}[sys.argv[1]]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(source))
import game_engine as ge


# Prior art — SFF test_characters.py (2026) aggressive input distribution and game, PS5 uses fixed streams.
# PSF (2023) cProfile. Unverified — lead to check "Python 3.12 cProfile pstats process_time".
def games(seed):
    rng = random.Random(seed)
    count = 0
    for _ in range(4):
        state = ge.create_game('final_destination', 'RUSH', 'GRAB')
        loop = ge.GameLoop(state, headless=True)
        for _ in range(6000):
            for f in state.fighters:
                f.input = ge.InputState(left=rng.random() > .6, right=rng.random() > .6,
                                        up=rng.random() > .8, down=rng.random() > .8,
                                        jump=rng.random() > .85, attack=rng.random() > .7,
                                        special=rng.random() > .85)
            count += 1
            if not loop.step():
                break
    return count


print(source, digest(Path(ge.__file__).read_bytes()), os.getloadavg())
for seed in range(5180, 5186):
    wall, cpu = perf_counter(), process_time()
    ticks = games(seed)
    seconds = perf_counter() - wall
    print(seed, ticks, 'wall us/tick', 1e6 * seconds / ticks, 'cpu us/tick', 1e6 * (process_time() - cpu) / ticks)
profile = cProfile.Profile()
profile.runcall(games, 5186)
pstats.Stats(profile).strip_dirs().sort_stats('tottime').print_stats(30)
