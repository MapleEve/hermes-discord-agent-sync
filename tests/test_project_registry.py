from __future__ import annotations

from pathlib import Path

from hermes_discord_agent_sync.config_models import DispatchConfig, ProjectChannelBinding
from hermes_discord_agent_sync.project_registry import ProjectRegistry


def make_config() -> DispatchConfig:
    return DispatchConfig(
        dispatch_channel_id='dispatch',
        default_project_key='alpha',
        project_channels=[
            ProjectChannelBinding(channel_id='1', project_key='alpha', project_dir=Path('/tmp/alpha'), channel_name='proj-alpha'),
            ProjectChannelBinding(channel_id='2', project_key='beta', project_dir=Path('/tmp/beta'), channel_name='proj-beta'),
        ],
    )


def test_project_registry_lookup_by_key_and_channel() -> None:
    registry = ProjectRegistry(make_config())
    assert registry.get_by_project_key('alpha') is not None
    assert registry.get_by_channel_id('2').project_key == 'beta'


def test_project_registry_candidate_matches() -> None:
    registry = ProjectRegistry(make_config())
    matches = registry.candidate_matches('please use proj-beta for this task')
    assert [m.project_key for m in matches] == ['beta']
