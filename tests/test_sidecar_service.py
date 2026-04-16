from __future__ import annotations

from pathlib import Path

from hermes_discord_agent_sync.binding_store import BindingStore, ThreadBindingRecord
from hermes_discord_agent_sync.config_models import DispatchConfig, ProjectChannelBinding
from hermes_discord_agent_sync.project_registry import ProjectRegistry
from hermes_discord_agent_sync.sidecar_models import DispatchRequest
from hermes_discord_agent_sync.sidecar_service import SidecarService


def make_service(tmp_path: Path) -> SidecarService:
    config = DispatchConfig(
        dispatch_channel_id='dispatch',
        default_project_key='alpha',
        project_channels=[
            ProjectChannelBinding(channel_id='11', project_key='alpha', project_dir=tmp_path / 'alpha', channel_name='proj-alpha'),
            ProjectChannelBinding(channel_id='22', project_key='beta', project_dir=tmp_path / 'beta', channel_name='proj-beta'),
        ],
    )
    registry = ProjectRegistry(config)
    store = BindingStore(tmp_path / 'bindings.json')
    return SidecarService(registry, store)


def test_sidecar_resolves_resume_from_thread_binding(tmp_path: Path) -> None:
    service = make_service(tmp_path)
    service.binding_store.put(ThreadBindingRecord(thread_id='thread-1', parent_channel_id='11', project_key='alpha', project_dir=str(tmp_path / 'alpha'), task_title='Existing task'))
    result = service.resolve_dispatch(DispatchRequest(channel_id='dispatch', author_id='u1', message='continue', thread_id='thread-1'))
    assert result.action == 'resume_thread'
    assert result.project_key == 'alpha'


def test_sidecar_resolves_create_thread_from_project_match(tmp_path: Path) -> None:
    service = make_service(tmp_path)
    result = service.resolve_dispatch(DispatchRequest(channel_id='dispatch', author_id='u1', message='please handle this in proj-beta'))
    assert result.action == 'create_thread'
    assert result.project_key == 'beta'
    assert result.parent_channel_id == '22'


def test_sidecar_resolves_clarify_when_ambiguous(tmp_path: Path) -> None:
    service = make_service(tmp_path)
    result = service.resolve_dispatch(DispatchRequest(channel_id='dispatch', author_id='u1', message='alpha beta both maybe'))
    assert result.action == 'clarify'
    assert result.candidate_projects == ['alpha', 'beta']
