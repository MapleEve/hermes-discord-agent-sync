from __future__ import annotations

from pathlib import Path
from typing import Optional

from .binding_store import ThreadBindingRecord
from .project_registry import ProjectRecord


def resolve_workdir_hint(*, thread_binding: Optional[ThreadBindingRecord] = None, project: Optional[ProjectRecord] = None) -> Optional[Path]:
    if thread_binding is not None and thread_binding.project_dir:
        return Path(thread_binding.project_dir)
    if project is not None:
        return Path(project.project_dir)
    return None
