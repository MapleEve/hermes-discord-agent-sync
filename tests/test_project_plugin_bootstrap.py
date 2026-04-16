from __future__ import annotations

import os
import sys
from pathlib import Path


def test_project_plugin_bootstrap_resolves_repo_package_import() -> None:
    plugin_init = Path(__file__).resolve().parents[1] / '.hermes' / 'plugins' / 'discord-dispatch-extension' / '__init__.py'
    text = plugin_init.read_text(encoding='utf-8')
    assert 'sys.path.insert(0, str(PROJECT_ROOT))' in text
    assert 'PROJECT_ROOT = PLUGIN_DIR.parents[2]' in text
