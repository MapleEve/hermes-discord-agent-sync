"""Hermes-first extension entrypoints.

This module is intentionally framework-light.
It defines the behavior we want to hook into Hermes native Discord handling:
- dispatch-channel intake
- project-channel selection
- thread binding persistence
- project_dir lookup for later tool/workdir injection
"""

from __future__ import annotations

from pathlib import Path

from .binding_store import BindingStore
from .config_models import DispatchConfig
from .dispatch_router import DispatchRouter


class HermesDiscordProjectExtension:
    def __init__(self, config: DispatchConfig, state_dir: Path) -> None:
        self.config = config
        self.router = DispatchRouter(config)
        self.bindings = BindingStore(state_dir / 'thread_bindings.json')

    def route_dispatch_message(self, text: str):
        return self.router.resolve_project(text)
