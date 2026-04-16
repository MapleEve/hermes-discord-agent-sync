from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config_models import DispatchConfig


def load_dispatch_config(path: str | Path) -> DispatchConfig:
    config_path = Path(path)
    with config_path.open('r', encoding='utf-8') as handle:
        payload: Any = json.load(handle)
    return DispatchConfig.from_dict(payload)
