"""PS5 paired random-policy evaluation."""
import argparse
from pathlib import Path
from time import perf_counter

from common import CHARACTERS, DEFAULT_SHIPPED, ROOT, digest, folder, hashes, save, weight
from match import ge, seed_all, sources
import evaluate
import torch


# Prior art — SFF evaluate_vs_random (2026) mirror and side rotation, SFF PolicyNetwork (2026).
# PS5 adds fixed paired seed streams and per-game scoring.
# Prior art — David's PS5 ruling (2026), A1 shares the match driver's delivered choice.
def evaluate_set(out, shipped=DEFAULT_SHIPPED):
    torch.set_num_threads(4)
    assert evaluate.create_game is ge.create_game and evaluate.GameLoop is ge.GameLoop
    assert Path(evaluate.__file__).resolve().parent == ROOT
    results = {}
    for name in CHARACTERS[:3] if shipped else CHARACTERS:
        path = weight(name, shipped)
        policy = evaluate.PolicyNetwork().to('cpu')
        policy.load(path)
        policy.eval()
        assert all(t.device.type == 'cpu' and torch.isfinite(t).all() for t in policy.parameters())
        opponent = evaluate.RandomPolicy()
        games = []
        begin = perf_counter()
        for seed in range(1, 101):
            seed_all(seed)
            torch.random.default_generator.manual_seed(seed)
            side = (seed - 1) % 2
            pair = (opponent, policy) if side else (policy, opponent)
            result = evaluate.run_evaluation_game(*pair, character=name)
            winner = result['winner']
            games.append(dict(seed=seed, policy_player=side, won=winner == side, winner=winner,
                              frames=result['frames'], final_stocks=result['final_stocks'],
                              final_damage=result['final_damage'], damage_dealt=result['damage_dealt']))
            if seed % 20 == 0:
                print(name, seed, 'games in', perf_counter() - begin, 's', flush=True)
        elapsed = perf_counter() - begin
        wins = sum(r['won'] for r in games)
        draws = sum(r['winner'] is None for r in games)
        results[name] = dict(path=str(path), sha256=digest(path.read_bytes()), wins=wins, win_rate=wins / 100,
                             losses=100 - wins - draws, unresolved=draws, frames=sum(r['frames'] for r in games),
                             elapsed_seconds=elapsed, games=games)
        print(name, wins, 'wins / 100, unresolved', draws, 'wall', elapsed, flush=True)
        save(out / f't2_{name.lower()}.json', results[name])
    save(out / 't2_vs_random.json', dict(sources={**sources(), **hashes([ROOT / 'evaluate.py', ROOT / 'policy.py'])},
         shipped=shipped, opponent='evaluate.RandomPolicy', mirror=True, odd_policy_player=0, stage='battlefield',
         stocks=3, frame_cap=10800, torch_threads=torch.get_num_threads(), results=results))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out')
    parser.add_argument('--shipped', action='store_true', default=DEFAULT_SHIPPED)
    args = parser.parse_args()
    evaluate_set(folder(args.out), args.shipped)
