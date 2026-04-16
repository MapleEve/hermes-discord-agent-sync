from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass(slots=True)
class ProjectChannelBinding:
    channel_id: str
    project_key: str
    project_dir: Path
    channel_name: Optional[str] = None
    category_id: Optional[str] = None


@dataclass(slots=True)
class DispatchConfig:
    dispatch_channel_id: str
    prompt_on_ambiguous_project: bool = True
    default_project_key: Optional[str] = None
    project_channels: list[ProjectChannelBinding] = field(default_factory=list)
