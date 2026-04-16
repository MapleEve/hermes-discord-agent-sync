from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(slots=True)
class DispatchRequest:
    channel_id: str
    author_id: str
    message: str
    thread_id: Optional[str] = None


@dataclass(slots=True)
class DispatchResponse:
    action: str
    reason: str
    project_key: Optional[str] = None
    parent_channel_id: Optional[str] = None
    task_title: Optional[str] = None
    candidate_projects: list[str] = field(default_factory=list)
    candidate_threads: list[str] = field(default_factory=list)
    scope_project_dir: Optional[str] = None
    forked_from_thread_id: Optional[str] = None
