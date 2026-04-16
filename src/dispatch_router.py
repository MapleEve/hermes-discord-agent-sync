from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from .config_models import DispatchConfig, ProjectChannelBinding


@dataclass(slots=True)
class DispatchDecision:
    project: Optional[ProjectChannelBinding]
    needs_clarification: bool
    reason: str
    matches: list[ProjectChannelBinding] = field(default_factory=list)


class DispatchRouter:
    def __init__(self, config: DispatchConfig) -> None:
        self.config = config

    @staticmethod
    def _same_projects(left: list[ProjectChannelBinding], right: list[ProjectChannelBinding]) -> bool:
        return [binding.project_key for binding in left] == [binding.project_key for binding in right]

    def resolve_project(self, text: str) -> DispatchDecision:
        normalized = (text or '').lower()
        project_key_matches: list[ProjectChannelBinding] = []
        channel_name_matches: list[ProjectChannelBinding] = []

        for binding in self.config.project_channels:
            project_key_pattern = rf'(?<![a-z0-9]){re.escape(binding.project_key.lower())}(?![a-z0-9])'
            if re.search(project_key_pattern, normalized):
                project_key_matches.append(binding)
            if binding.channel_name and binding.channel_name.lower() in normalized:
                channel_name_matches.append(binding)

        if len(channel_name_matches) == 1:
            if not project_key_matches or self._same_projects(channel_name_matches, project_key_matches):
                return DispatchDecision(
                    project=channel_name_matches[0],
                    needs_clarification=False,
                    reason='matched_channel_name',
                    matches=channel_name_matches.copy(),
                )

        if len(project_key_matches) == 1:
            return DispatchDecision(
                project=project_key_matches[0],
                needs_clarification=False,
                reason='matched_project_key',
                matches=project_key_matches.copy(),
            )

        if len(project_key_matches) > 1:
            return DispatchDecision(
                project=None,
                needs_clarification=self.config.prompt_on_ambiguous_project,
                reason='ambiguous_project',
                matches=project_key_matches.copy(),
            )

        if len(channel_name_matches) > 1:
            return DispatchDecision(
                project=None,
                needs_clarification=self.config.prompt_on_ambiguous_project,
                reason='ambiguous_project',
                matches=channel_name_matches.copy(),
            )

        if self.config.default_project_key:
            for binding in self.config.project_channels:
                if binding.project_key.lower() == self.config.default_project_key.lower():
                    return DispatchDecision(
                        project=binding,
                        needs_clarification=False,
                        reason='default_project',
                        matches=[binding],
                    )
        return DispatchDecision(
            project=None,
            needs_clarification=self.config.prompt_on_ambiguous_project,
            reason='no_project_match',
            matches=[],
        )
