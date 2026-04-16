from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping


def load_dotenv_file(path: str | Path) -> dict[str, str]:
    env_path = Path(path)
    values: dict[str, str] = {}
    if not env_path.exists():
        return values

    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


def merge_env(*sources: Mapping[str, str]) -> dict[str, str]:
    merged: dict[str, str] = {}
    for source in sources:
        for key, value in source.items():
            if value not in (None, ''):
                merged[str(key)] = str(value)
    return merged


def resolve_state_dir(env: Mapping[str, str] | None = None) -> Path:
    source = env or os.environ
    return Path(source.get('HDS_STATE_DIR', '.local/state'))
