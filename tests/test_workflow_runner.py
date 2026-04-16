from __future__ import annotations

from pathlib import Path

from hermes_discord_agent_sync.binding_store import ThreadBindingRecord
from hermes_discord_agent_sync.config_models import DispatchConfig, ProjectChannelBinding
from hermes_discord_agent_sync.hermes_extension import HermesDiscordProjectExtension
from hermes_discord_agent_sync.integration_types import HermesMessage, HermesMessageContext
from hermes_discord_agent_sync.project_registry import ProjectRegistry
from hermes_discord_agent_sync.sidecar_models import DispatchRequest
from hermes_discord_agent_sync.workflow_runner import (
    LocalWorkflowRunner,
    build_local_workflow_runner,
    plan_from_extension_decision,
)


def make_project(project_key: str, channel_id: str, tmp_path: Path) -> ProjectChannelBinding:
    return ProjectChannelBinding(
        channel_id=channel_id,
        project_key=project_key,
        project_dir=tmp_path / project_key,
        channel_name=f'proj-{project_key}',
    )


def make_runner(tmp_path: Path) -> tuple[LocalWorkflowRunner, HermesDiscordProjectExtension]:
    alpha = make_project('alpha', '11', tmp_path)
    beta = make_project('beta', '22', tmp_path)
    config = DispatchConfig(
        dispatch_channel_id='dispatch',
        default_project_key='alpha',
        project_channels=[alpha, beta],
    )
    extension = HermesDiscordProjectExtension(config=config, state_dir=tmp_path)
    runner = LocalWorkflowRunner.from_components(ProjectRegistry(config), extension.bindings)
    return runner, extension


def test_runner_creates_thread_plan_from_dispatch_channel_match(tmp_path: Path) -> None:
    runner, _ = make_runner(tmp_path)

    plan = runner.plan(
        DispatchRequest(channel_id='dispatch', author_id='u1', message='please handle this in proj-beta'),
    )

    assert plan.action == 'create_thread_in_project_channel'
    assert plan.reason == 'matched_project'
    assert plan.project_key == 'beta'
    assert plan.target_channel_id == '22'
    assert plan.task_title == 'please handle this in proj-beta'
    assert plan.workdir_hint == tmp_path / 'beta'
    assert plan.should_create_thread_in_project_channel is True


def test_runner_returns_project_channel_chat_plan_with_workdir_hint(tmp_path: Path) -> None:
    runner, _ = make_runner(tmp_path)

    plan = runner.plan(
        DispatchRequest(channel_id='11', author_id='u1', message='look at current project structure'),
    )

    assert plan.action == 'handle_in_project_channel'
    assert plan.reason == 'project_channel_scoped_chat'
    assert plan.project_key == 'alpha'
    assert plan.target_channel_id == '11'
    assert plan.workdir_hint == tmp_path / 'alpha'
    assert plan.should_handle_in_project_channel is True


def test_runner_creates_new_thread_plan_from_project_channel_new_session(tmp_path: Path) -> None:
    runner, _ = make_runner(tmp_path)

    plan = runner.plan(
        DispatchRequest(channel_id='11', author_id='u1', message='/new implement login page'),
    )

    assert plan.action == 'create_thread_in_project_channel'
    assert plan.reason == 'project_channel_new_session'
    assert plan.project_key == 'alpha'
    assert plan.target_channel_id == '11'
    assert plan.task_title == '/new implement login page'
    assert plan.workdir_hint == tmp_path / 'alpha'


def test_runner_resumes_existing_thread_from_project_channel_command(tmp_path: Path) -> None:
    runner, extension = make_runner(tmp_path)
    extension.bindings.put(
        ThreadBindingRecord(
            thread_id='thread-123',
            parent_channel_id='11',
            project_key='alpha',
            project_dir=str(tmp_path / 'alpha'),
            task_title='Existing task',
        )
    )

    plan = runner.plan(
        DispatchRequest(channel_id='11', author_id='u1', message='/resume thread-123'),
    )

    assert plan.action == 'resume_existing_thread'
    assert plan.reason == 'project_channel_resume'
    assert plan.project_key == 'alpha'
    assert plan.target_channel_id == '11'
    assert plan.target_thread_id == 'thread-123'
    assert plan.task_title == 'Existing task'
    assert plan.workdir_hint == tmp_path / 'alpha'
    assert plan.candidate_threads == ['thread-123']
    assert plan.should_resume_existing_thread is True


def test_runner_forks_existing_thread_from_project_channel_command(tmp_path: Path) -> None:
    runner, extension = make_runner(tmp_path)
    extension.bindings.put(
        ThreadBindingRecord(
            thread_id='thread-123',
            parent_channel_id='11',
            project_key='alpha',
            project_dir=str(tmp_path / 'alpha'),
            task_title='Existing task',
        )
    )

    plan = runner.plan(
        DispatchRequest(channel_id='11', author_id='u1', message='/fork thread-123 new idea'),
    )

    assert plan.action == 'fork_existing_thread'
    assert plan.reason == 'project_channel_fork'
    assert plan.project_key == 'alpha'
    assert plan.target_channel_id == '11'
    assert plan.source_thread_id == 'thread-123'
    assert plan.task_title == 'new idea'
    assert plan.workdir_hint == tmp_path / 'alpha'
    assert plan.candidate_threads == ['thread-123']
    assert plan.should_fork_existing_thread is True


def test_runner_resumes_existing_thread_from_thread_message_binding(tmp_path: Path) -> None:
    runner, extension = make_runner(tmp_path)
    extension.bindings.put(
        ThreadBindingRecord(
            thread_id='thread-123',
            parent_channel_id='11',
            project_key='alpha',
            project_dir=str(tmp_path / 'alpha'),
            task_title='Existing task',
        )
    )

    plan = runner.plan(
        DispatchRequest(channel_id='dispatch', author_id='u1', message='continue', thread_id='thread-123'),
    )

    assert plan.action == 'resume_existing_thread'
    assert plan.reason == 'existing_thread_binding'
    assert plan.project_key == 'alpha'
    assert plan.target_channel_id == '11'
    assert plan.target_thread_id == 'thread-123'
    assert plan.workdir_hint == tmp_path / 'alpha'


def test_runner_maps_extension_decisions_into_local_work_plans(tmp_path: Path) -> None:
    runner, extension = make_runner(tmp_path)
    create_decision = extension.decide_extension_action(
        HermesMessage(message_id='m1', content='please route this to proj-beta', author_id='u1'),
        HermesMessageContext(channel_id='dispatch'),
    )
    create_plan = plan_from_extension_decision(create_decision)

    assert create_plan.action == 'create_thread_in_project_channel'
    assert create_plan.project_key == 'beta'
    assert create_plan.target_channel_id == '22'
    assert create_plan.workdir_hint == tmp_path / 'beta'

    extension.plan_thread_workflow(
        thread_id='thread-321',
        parent_channel_id='11',
        task_title='Existing task',
        session_key='session-321',
    )
    resume_decision = extension.decide_extension_action(
        HermesMessage(message_id='m2', content='continue', author_id='u1'),
        HermesMessageContext(channel_id='thread-321', thread_id='thread-321', parent_channel_id='11'),
    )
    resume_plan = plan_from_extension_decision(resume_decision)

    assert resume_plan.action == 'resume_existing_thread'
    assert resume_plan.project_key == 'alpha'
    assert resume_plan.target_channel_id == '11'
    assert resume_plan.target_thread_id == 'thread-321'
    assert resume_plan.workdir_hint == tmp_path / 'alpha'

    built_runner = build_local_workflow_runner(extension)
    built_plan = built_runner.plan(
        DispatchRequest(channel_id='11', author_id='u1', message='look at current project structure'),
    )
    assert built_plan.action == 'handle_in_project_channel'
    assert built_plan.workdir_hint == tmp_path / 'alpha'
