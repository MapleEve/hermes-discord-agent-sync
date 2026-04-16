from __future__ import annotations

from pathlib import Path

from hermes_discord_agent_sync.binding_store import ThreadBindingRecord
from hermes_discord_agent_sync.project_registry import ProjectRecord
from hermes_discord_agent_sync.workdir_strategy import resolve_workdir_hint


def test_workdir_hint_prefers_thread_binding(tmp_path: Path) -> None:
    project = ProjectRecord(project_key='alpha', channel_id='11', project_dir=tmp_path / 'alpha')
    binding = ThreadBindingRecord(thread_id='t1', parent_channel_id='11', project_key='alpha', project_dir=str(tmp_path / 'alpha-thread'), task_title='Task')
    assert resolve_workdir_hint(thread_binding=binding, project=project) == tmp_path / 'alpha-thread'


def test_workdir_hint_uses_project_when_no_thread_binding(tmp_path: Path) -> None:
    project = ProjectRecord(project_key='alpha', channel_id='11', project_dir=tmp_path / 'alpha')
    assert resolve_workdir_hint(project=project) == tmp_path / 'alpha'


def test_workdir_hint_none_when_no_scope() -> None:
    assert resolve_workdir_hint() is None
