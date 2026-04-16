from __future__ import annotations

import importlib.util
from pathlib import Path

from hermes_discord_agent_sync.binding_store import ThreadBindingRecord
from hermes_discord_agent_sync.config_models import DispatchConfig, ProjectChannelBinding
from hermes_discord_agent_sync.hermes_extension import HermesDiscordProjectExtension

PLUGIN_PATH = Path(__file__).resolve().parents[1] / '.hermes' / 'plugins' / 'discord-dispatch-extension' / '__init__.py'


def _load_plugin_module():
    spec = importlib.util.spec_from_file_location('discord_dispatch_extension_plugin', PLUGIN_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _make_extension(tmp_path: Path) -> HermesDiscordProjectExtension:
    config = DispatchConfig(
        dispatch_channel_id='dispatch',
        default_project_key='alpha',
        project_channels=[
            ProjectChannelBinding(channel_id='11', project_key='alpha', project_dir=tmp_path / 'alpha', channel_name='proj-alpha'),
            ProjectChannelBinding(channel_id='22', project_key='beta', project_dir=tmp_path / 'beta', channel_name='proj-beta'),
        ],
    )
    return HermesDiscordProjectExtension(config=config, state_dir=tmp_path)


def test_render_plan_context_for_project_channel_chat(tmp_path: Path) -> None:
    module = _load_plugin_module()
    extension = _make_extension(tmp_path)
    runner = module.build_local_workflow_runner(extension)
    plan = runner.plan(module.DispatchRequest(channel_id='11', author_id='u1', message='look at current project structure'))
    text = module._render_plan_context(plan)
    assert 'Project-scoped channel chat' in text
    assert 'workdir_hint=' in text


def test_render_plan_context_for_resume_thread(tmp_path: Path) -> None:
    module = _load_plugin_module()
    extension = _make_extension(tmp_path)
    extension.bindings.put(ThreadBindingRecord(thread_id='thread-1', parent_channel_id='11', project_key='alpha', project_dir=str(tmp_path / 'alpha'), task_title='Existing task'))
    runner = module.build_local_workflow_runner(extension)
    plan = runner.plan(module.DispatchRequest(channel_id='11', author_id='u1', message='/resume thread-1'))
    text = module._render_plan_context(plan)
    assert 'Resume existing thread' in text
    assert 'thread_id=thread-1' in text


def test_render_plan_context_for_fork_thread(tmp_path: Path) -> None:
    module = _load_plugin_module()
    extension = _make_extension(tmp_path)
    extension.bindings.put(ThreadBindingRecord(thread_id='thread-1', parent_channel_id='11', project_key='alpha', project_dir=str(tmp_path / 'alpha'), task_title='Existing task'))
    runner = module.build_local_workflow_runner(extension)
    plan = runner.plan(module.DispatchRequest(channel_id='11', author_id='u1', message='/fork thread-1 investigate alt approach'))
    text = module._render_plan_context(plan)
    assert 'Fork existing thread' in text
    assert 'source_thread_id=thread-1' in text
