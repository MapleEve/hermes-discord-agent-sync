from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from .config_models import DispatchConfig, ProjectChannelBinding


@dataclass(slots=True)
class ProjectRecord:
    project_key: str
    channel_id: str
    project_dir: Path
    channel_name: Optional[str] = None
    category_id: Optional[str] = None


class ProjectRegistry:
    def __init__(self, config: DispatchConfig) -> None:
        self.config = config
        self._records = {
            binding.project_key: ProjectRecord(
                project_key=binding.project_key,
                channel_id=binding.channel_id,
                project_dir=binding.project_dir,
                channel_name=binding.channel_name,
                category_id=binding.category_id,
            )
            for binding in config.project_channels
        }

    def list_projects(self) -> list[ProjectRecord]:
        return list(self._records.values())

    def get_by_project_key(self, project_key: str) -> Optional[ProjectRecord]:
        return self._records.get(project_key)

    def get_by_channel_id(self, channel_id: str) -> Optional[ProjectRecord]:
        normalized = str(channel_id)
        for record in self._records.values():
            if record.channel_id == normalized:
                return record
        return None

    def candidate_matches(self, text: str) -> list[ProjectRecord]:
        normalized = (text or '').lower()
        matches: list[ProjectRecord] = []
        for record in self._records.values():
            if record.project_key.lower() in normalized:
                matches.append(record)
                continue
            if record.channel_name and record.channel_name.lower() in normalized:
                matches.append(record)
        return matches
