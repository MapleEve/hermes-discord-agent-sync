from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .config_models import DispatchConfig, ProjectChannelBinding


@dataclass(slots=True)
class DispatchDecision:
    project: Optional[ProjectChannelBinding]
    needs_clarification: bool
    reason: str


class DispatchRouter:
    def __init__(self, config: DispatchConfig) -> None:
        self.config = config

    def resolve_project(self, text: str) -> DispatchDecision:
        normalized = (text or '').lower()
        for binding in self.config.project_channels:
            if binding.project_key.lower() in normalized:
                return DispatchDecision(project=binding, needs_clarification=False, reason='matched_project_key')
            if binding.channel_name and binding.channel_name.lower() in normalized:
                return DispatchDecision(project=binding, needs_clarification=False, reason='matched_channel_name')
        if self.config.default_project_key:
            for binding in self.config.project_channels:
                if binding.project_key == self.config.default_project_key:
                    return DispatchDecision(project=binding, needs_clarification=False, reason='default_project')
        return DispatchDecision(project=None, needs_clarification=self.config.prompt_on_ambiguous_project, reason='ambiguous_project')
