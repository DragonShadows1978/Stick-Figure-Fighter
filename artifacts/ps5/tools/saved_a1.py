"""PS5_PT_A1 T2 report for completed T1 outputs."""
from pathlib import Path

from common import CHARACTERS, PS5, ROOT, digest, folder, load, save, weight
from match import SOURCE
import vs_random


# Prior art — SFF PS5_PT vs_random (2026), unchanged paired evaluator.
# A1 limits reporting to complete 400-game files recorded by the interrupted run.
def report():
    assert SOURCE == ROOT
    out = folder(PS5 / 'a1/retrained_partial')
    log = PS5 / 't1_training/a1'
    assert (log / 'train.exit').read_text().strip() == 'rc=124'
    saved = {}
    for name in CHARACTERS:
        path = weight(name, shipped=False)
        receipt = log / (name.lower() + '.json')
        if not path.exists():
            assert not receipt.exists()
            continue
        result = load(receipt)
        assert result['character'] == name and result['games'] == 400 and result['updates'] == 40
        assert path == Path(result['path']) and digest(path.read_bytes()) == result['sha256']
        saved[name] = result['sha256']
    assert tuple(saved) == ('FLEX', 'RUSH')
    save(out / 'scope.json', dict(status='PARTIAL', available=saved,
                                  absent=[n for n in CHARACTERS if n not in saved], training_exit=124))
    vs_random.CHARACTERS = tuple(saved)
    vs_random.evaluate_set(out, shipped=False)


if __name__ == '__main__':
    report()
