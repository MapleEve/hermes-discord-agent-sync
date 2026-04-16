from __future__ import annotations

from pathlib import Path

import pytest

try:
    from hermes_discord_agent_sync.binding_store import BindingStore, ThreadBindingRecord
    from hermes_discord_agent_sync.config_models import DispatchConfig, ProjectChannelBinding
    from hermes_discord_agent_sync.hermes_extension import HermesDiscordProjectExtension
    from hermes_discord_agent_sync.thread_service import ThreadWorkflowService
except ImportError:  # pragma: no cover - compatibility fallback during package transition
    from src.binding_store import BindingStore, ThreadBindingRecord
    from src.config_models import DispatchConfig, ProjectChannelBinding
    from src.hermes_extension import HermesDiscordProjectExtension
    from src.thread_service import ThreadWorkflowService


def make_project(project_key: str, tmp_path: Path) -> ProjectChannelBinding:
    return ProjectChannelBinding(
        channel_id=f'channel-{project_key}',
        project_key=project_key,
        project_dir=tmp_path / project_key,
        channel_name=f'{project_key}-room',
    )


def make_service(tmp_path: Path, *projects: ProjectChannelBinding) -> ThreadWorkflowService:
    config = DispatchConfig(dispatch_channel_id='dispatch', project_channels=list(projects))
    return ThreadWorkflowService(config=config, bindings=BindingStore(tmp_path / 'bindings.json'))


def test_create_binding_record_uses_resolved_project_selection(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    service = make_service(tmp_path, alpha)

    record = service.create_binding_record(
        thread_id='thread-123',
        task_title='Investigate flaky test',
        project=alpha,
        session_key='session-123',
    )

    assert record == ThreadBindingRecord(
        thread_id='thread-123',
        parent_channel_id='channel-alpha',
        project_key='alpha',
        project_dir=str(tmp_path / 'alpha'),
        task_title='Investigate flaky test',
        session_key='session-123',
    )


def test_create_binding_record_from_parent_inherits_project_dir(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    service = make_service(tmp_path, alpha)

    record = service.create_binding_record_from_parent(
        thread_id='thread-123',
        parent_channel_id='channel-alpha',
        task_title='Investigate flaky test',
    )

    assert record.parent_channel_id == 'channel-alpha'
    assert record.project_key == 'alpha'
    assert record.project_dir == str(tmp_path / 'alpha')


def test_plan_thread_workflow_creates_and_persists_new_thread_binding(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    service = make_service(tmp_path, alpha)

    decision = service.plan_thread_workflow(
        thread_id='thread-123',
        task_title='Investigate flaky test',
        project=alpha,
        session_key='session-123',
    )

    assert decision.action == 'create_thread'
    assert decision.should_create_thread is True
    assert decision.should_resume_thread is False
    assert decision.existing_binding is None
    assert decision.binding == ThreadBindingRecord(
        thread_id='thread-123',
        parent_channel_id='channel-alpha',
        project_key='alpha',
        project_dir=str(tmp_path / 'alpha'),
        task_title='Investigate flaky test',
        session_key='session-123',
    )
    assert service.bindings.get('thread-123') == decision.binding
    assert service.get_project_dir_for_thread('thread-123') == tmp_path / 'alpha'


def test_plan_thread_workflow_resumes_existing_thread_binding(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    service = make_service(tmp_path, alpha)
    existing = ThreadBindingRecord(
        thread_id='thread-123',
        parent_channel_id='channel-alpha',
        project_key='alpha',
        project_dir=str(tmp_path / 'alpha'),
        task_title='Original task',
        session_key='session-1',
    )
    service.bindings.put(existing)

    decision = service.plan_thread_workflow(
        thread_id='thread-123',
        task_title='Updated title should be ignored',
        project=alpha,
        session_key='session-2',
    )

    assert decision.action == 'resume_thread'
    assert decision.should_create_thread is False
    assert decision.should_resume_thread is True
    assert decision.binding == existing
    assert decision.existing_binding == existing
    assert service.bindings.get('thread-123') == existing


def test_plan_thread_workflow_can_infer_project_from_parent_channel(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    service = make_service(tmp_path, alpha)

    decision = service.plan_thread_workflow(
        thread_id='thread-123',
        parent_channel_id='channel-alpha',
        task_title='Investigate flaky test',
    )

    assert decision.action == 'create_thread'
    assert decision.binding.parent_channel_id == 'channel-alpha'
    assert decision.binding.project_dir == str(tmp_path / 'alpha')


def test_plan_thread_workflow_requires_project_or_parent_channel(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    service = make_service(tmp_path, alpha)

    with pytest.raises(ValueError, match='project or parent_channel_id is required'):
        service.plan_thread_workflow(thread_id='thread-123', task_title='Investigate flaky test')


def test_extension_exposes_thread_workflow_helpers(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    config = DispatchConfig(dispatch_channel_id='dispatch', project_channels=[alpha])
    extension = HermesDiscordProjectExtension(config=config, state_dir=tmp_path)

    record = extension.create_thread_binding_from_parent(
        thread_id='thread-123',
        parent_channel_id='channel-alpha',
        task_title='Investigate flaky test',
    )
    decision = extension.plan_thread_workflow(
        thread_id='thread-123',
        task_title='Investigate flaky test',
        parent_channel_id='channel-alpha',
    )

    assert record.project_key == 'alpha'
    assert record.project_dir == str(tmp_path / 'alpha')
    assert decision.action == 'create_thread'
    assert extension.bindings.get('thread-123') == decision.binding
