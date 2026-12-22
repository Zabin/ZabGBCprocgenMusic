import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope='session')
def rom_path(tmp_path_factory):
    """A freshly built ROM, so tests never pass against a stale one."""
    from build_rom import build
    path = tmp_path_factory.mktemp('rom') / 'Driftune.gbc'
    path.write_bytes(build()[0])
    return path


@pytest.fixture
def game(rom_path):
    from driftune.emulator import Driftune
    d = Driftune(rom_path)
    yield d
    d.stop()
