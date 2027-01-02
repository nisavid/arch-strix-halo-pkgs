from __future__ import annotations

import os
from pathlib import Path

import pytest


@pytest.fixture
def no_real_sudo(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """Put a sudo that always fails first in PATH, so a test can't reach the real one."""
    directory: Path = tmp_path_factory.mktemp("no-real-sudo")
    sudo = directory / "sudo"
    sudo.write_text('#!/bin/sh\necho "stand-in sudo refused: $*" >&2\nexit 97\n')
    sudo.chmod(0o755)
    monkeypatch.setenv("PATH", f"{directory}:{os.environ['PATH']}")
