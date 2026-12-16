"""PS4 run paths and records."""
from hashlib import sha256
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PS4 = ROOT / 'artifacts/ps4'
BASE = PS4 / 'baseline'
PIN = BASE / 'pin_58d6505'
SEEDS = range(20261213, 20261234)
TICKS = 3600
ROSTER = ('RUSH', 'ZONE')
WEIGHTS = tuple(Path('checkpoints/char_variety') / (c.lower() + '_policy.npz') for c in ROSTER)
SIZE = 1280, 720


def folder(arg):
    assert __debug__ and Path.cwd() == ROOT
    assert os.environ['DISPLAY'] == ':2' and os.environ['OPENBLAS_NUM_THREADS'] == '1'
    path = Path(arg).resolve()
    assert path.is_relative_to(PS4) and path != PS4 and not path.is_relative_to(PS4 / 'lead')
    path.mkdir(exist_ok=True, parents=True)
    return path


# Prior art — NIST (2015), FIPS 180-4 SHA-256 and SFF PS3 (2026) records. PS4 hashes both arms.
# Unverified — lead to check "FIPS 180-4 SHA-256".
def digest(data):
    return sha256(data).hexdigest()


def canonical(obj, default=None):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False, default=default).encode()


def save(path, obj):
    with path.open('x') as target:
        json.dump(obj, target, indent=2, allow_nan=False)
        target.write('\n')


def load(path):
    return json.loads(path.read_bytes())
