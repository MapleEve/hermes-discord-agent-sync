"""Workspace binding models for Discord channel/thread routing.

This file intentionally starts small.
The first production feature will be channel -> project_dir binding with thread inheritance.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(slots=True)
class ProjectChannelBinding:
    channel_id: str
    project_key: str
    project_dir: Path
    channel_name: Optional[str] = None


@dataclass(slots=True)
class ThreadBinding:
    thread_id: str
    parent_channel_id: str
    project_key: str
    project_dir: Path
    task_title: str
