import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _classic_renderer_for_ps_tests(request, monkeypatch):
    """The test_ps* suites exercise the classic (Cairo canvas) renderer and its robot fighters."""
    if request.module.__name__.startswith("test_ps"):
        monkeypatch.setenv("SFF_THEME", "classic")
        monkeypatch.setenv("SFF_FIGHTERS", "gait")
