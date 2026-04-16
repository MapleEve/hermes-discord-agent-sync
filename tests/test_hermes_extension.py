from __future__ import annotations

from pathlib import Path

try:
    from hermes_discord_agent_sync.config_models import DispatchConfig, ProjectChannelBinding
    from hermes_discord_agent_sync.hermes_extension import HermesDiscordProjectExtension
    from hermes_discord_agent_sync.integration_types import HermesMessage, HermesMessageContext
except ImportError:  # pragma: no cover - compatibility fallback during package transition
    from src.config_models import DispatchConfig, ProjectChannelBinding
    from src.hermes_extension import HermesDiscordProjectExtension
    from src.integration_types import HermesMessage, HermesMessageContext


def make_project(project_key: str, tmp_path: Path) -> ProjectChannelBinding:
    return ProjectChannelBinding(
        channel_id=f'channel-{project_key}',
        project_key=project_key,
        project_dir=tmp_path / project_key,
        channel_name=f'{project_key}-room',
    )


def make_extension(
    tmp_path: Path,
    *projects: ProjectChannelBinding,
    prompt_on_ambiguous_project: bool = True,
    default_project_key: str | None = None,
) -> HermesDiscordProjectExtension:
    return HermesDiscordProjectExtension(
        config=DispatchConfig(
            dispatch_channel_id='dispatch',
            prompt_on_ambiguous_project=prompt_on_ambiguous_project,
            default_project_key=default_project_key,
            project_channels=list(projects),
        ),
        state_dir=tmp_path,
    )


def make_message(content: str) -> HermesMessage:
    return HermesMessage(message_id='message-1', content=content, author_id='user-1')


def test_decide_extension_action_ignores_non_dispatch_channel_messages(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    extension = make_extension(tmp_path, alpha)

    decision = extension.decide_extension_action(
        make_message('Please route to alpha.'),
        HermesMessageContext(channel_id='channel-alpha'),
    )

    assert decision.action == 'ignore'
    assert decision.should_ignore is True
    assert decision.reason == 'channel_not_handled'


def test_decide_extension_action_asks_for_clarification_on_ambiguous_dispatch_message(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    beta = make_project('beta', tmp_path)
    extension = make_extension(tmp_path, alpha, beta)

    decision = extension.decide_extension_action(
        make_message('Route this to alpha and beta.'),
        HermesMessageContext(channel_id='dispatch'),
    )

    assert decision.action == 'ask_user_for_clarification'
    assert decision.should_ask_user_for_clarification is True
    assert decision.reason == 'ambiguous_project'
    assert decision.clarification_matches == [alpha, beta]
    assert decision.dispatch is not None
    assert decision.dispatch.matches == [alpha, beta]


def test_decide_extension_action_ignores_unmatched_dispatch_message_when_prompting_disabled(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    extension = make_extension(tmp_path, alpha, prompt_on_ambiguous_project=False)

    decision = extension.decide_extension_action(
        make_message('No routing hints are present.'),
        HermesMessageContext(channel_id='dispatch'),
    )

    assert decision.action == 'ignore'
    assert decision.reason == 'no_project_match'
    assert decision.dispatch is not None
    assert decision.dispatch.matches == []


def test_decide_extension_action_creates_thread_from_dispatch_message(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    extension = make_extension(tmp_path, alpha)

    decision = extension.decide_extension_action(
        make_message('Please route this to alpha for triage.'),
        HermesMessageContext(channel_id='dispatch'),
        task_title='Investigate flaky test',
    )

    assert decision.action == 'create_thread'
    assert decision.should_create_thread is True
    assert decision.reason == 'matched_project_key'
    assert decision.project == alpha
    assert decision.task_title == 'Investigate flaky test'
    assert decision.workdir_hint == tmp_path / 'alpha'


def test_decide_extension_action_resumes_bound_thread_and_exposes_project_dir_lookup(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    extension = make_extension(tmp_path, alpha)
    binding = extension.plan_thread_workflow(
        thread_id='thread-123',
        parent_channel_id='channel-alpha',
        task_title='Investigate flaky test',
        session_key='session-123',
    ).binding

    decision = extension.decide_extension_action(
        make_message('Any update here?'),
        HermesMessageContext(channel_id='thread-123', thread_id='thread-123', parent_channel_id='channel-alpha'),
    )

    assert extension.lookup_thread_binding('thread-123') == binding
    assert extension.get_project_dir_for_thread('thread-123') == tmp_path / 'alpha'
    assert decision.action == 'resume_thread'
    assert decision.should_resume_thread is True
    assert decision.reason == 'thread_binding_found'
    assert decision.binding == binding
    assert decision.workdir_hint == tmp_path / 'alpha'


def test_decide_extension_action_ignores_unbound_thread_messages(tmp_path: Path) -> None:
    alpha = make_project('alpha', tmp_path)
    extension = make_extension(tmp_path, alpha)

    decision = extension.decide_extension_action(
        make_message('Any update here?'),
        HermesMessageContext(channel_id='thread-404', thread_id='thread-404', parent_channel_id='channel-alpha'),
    )

    assert decision.action == 'ignore'
    assert decision.reason == 'thread_binding_not_found'
