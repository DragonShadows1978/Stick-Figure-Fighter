"""PS4 A1 single-case pytest with pinned start or native delivery."""
import sys

import pytest

from common import PIN, ROOT, digest
from match import SOURCE, ge, sources

sys.path.insert(1, str(ROOT))
case = 'tests/test_ps1.py::test_hit_flash_dodge_and_projectile_paths'
test_hash = digest((ROOT / 'tests/test_ps1.py').read_bytes())


# Prior art — SFF PS1 (2026) input script and PS4 control (2026) last airborne input.
# McKeeman (1998) differential testing. A1 pairs the actual pytest case at y=510.
# Unverified — lead to check "McKeeman Differential Testing for Software".
def at_floor(state, *args, **kwargs):
    initialize(state, *args, **kwargs)
    assert [f.position.y for f in state.fighters] == [500, 500]
    for f in state.fighters:
        f.position.y = 510.0
    print('Pinned start', [f.position.y for f in state.fighters])


if __name__ == '__main__':
    assert test_hash == 'ec1d09c7da09303c244bd2b48217f521180027f0d63992af127a3a22efb38b04'
    print('Unchanged case', case, test_hash, sources())
    initialize = ge.GameState.__init__
    if SOURCE == PIN:
        ge.GameState.__init__ = at_floor
    try:
        sys.exit(pytest.main(['-q', '-s', '-p', 'no:cacheprovider', case]))
    finally:
        ge.GameState.__init__ = initialize
