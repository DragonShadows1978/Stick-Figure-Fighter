"""PS5 paths, weights and receipts."""
from hashlib import sha256
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PS5 = ROOT / 'artifacts/ps5'
BASE = PS5 / 'baseline'
FINAL = PS5 / 'final'
PIN = BASE / 'pin_2ac8a88'
SEEDS = range(20261213, 20261234)
TICKS = 3600
ROSTER = ('RUSH', 'ZONE')
CHARACTERS = ('FLEX', 'RUSH', 'ZONE', 'GRAB')
SHIPPED = Path('checkpoints/char_variety')
RETRAINED = Path('checkpoints/char_variety_ps5')
# Prior art — David's PS5 ruling (2026), PS5_PT_A1 fixes the delivered choice after measured T2.
DEFAULT = SHIPPED
DEFAULT_SHIPPED = DEFAULT == SHIPPED


# Prior art — SFF PS4 common.py (2026). PS5 adds a policy-set selector and CPU constraints.
def weight(name, shipped=DEFAULT_SHIPPED):
    return (SHIPPED if shipped else RETRAINED) / (name.lower() + '_policy.npz')


def weights(shipped=DEFAULT_SHIPPED):
    return tuple(weight(name, shipped) for name in ROSTER)


def folder(arg):
    assert __debug__ and Path.cwd() == ROOT
    assert os.environ['DISPLAY'] == ':2' and os.environ['OPENBLAS_NUM_THREADS'] == '1'
    assert os.environ['CUDA_VISIBLE_DEVICES'] == '' and os.environ['PYTHONDONTWRITEBYTECODE'] == '1'
    path = Path(arg).resolve()
    assert path.is_relative_to(PS5) and path != PS5 and not path.is_relative_to(PS5 / 'lead')
    path.mkdir(exist_ok=True, parents=True)
    return path


# Prior art — NIST FIPS 180-4 (2015) SHA-256, SFF PS3/4 (2026) canonical rows.
# Unverified — lead to check "FIPS 180-4 SHA-256".
def digest(data):
    return sha256(data).hexdigest()


def hashes(paths):
    return {str(path.relative_to(ROOT) if path.is_absolute() else path): digest(path.read_bytes()) for path in paths}


def canonical(obj, default=None):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False, default=default).encode()


def save(path, obj):
    with path.open('x') as target:
        json.dump(obj, target, indent=2, allow_nan=False)
        target.write('\n')


def load(path):
    return json.loads(path.read_bytes())
