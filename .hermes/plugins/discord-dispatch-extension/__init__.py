from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from hermes_discord_agent_sync.config_loader import load_dispatch_config
from hermes_discord_agent_sync.env_tools import load_dotenv_file, merge_env, resolve_state_dir
from hermes_discord_agent_sync.hermes_extension import HermesDiscordProjectExtension
from hermes_discord_agent_sync.integration_types import HermesMessage, HermesMessageContext
from hermes_discord_agent_sync.sidecar_models import DispatchRequest
from hermes_discord_agent_sync.workflow_runner import build_local_workflow_runner

_EXTENSION = None


def _build_extension() -> HermesDiscordProjectExtension | None:
    env_file = Path('.env.local')
    merged_env = merge_env(load_dotenv_file(env_file), dict(os.environ))
    config_path = Path('config/dispatch.local.json')
    if not config_path.exists():
        config_path = Path('config/dispatch.test.json')
    if not config_path.exists():
        return None
    try:
        config = load_dispatch_config(config_path)
    except Exception:
        return None
    state_dir = resolve_state_dir(merged_env)
    return HermesDiscordProjectExtension(config=config, state_dir=state_dir)


def _get_extension() -> HermesDiscordProjectExtension | None:
    global _EXTENSION
    if _EXTENSION is None:
        _EXTENSION = _build_extension()
    return _EXTENSION


def _extract_channel_id(**kwargs: Any) -> str | None:
    for key in ('chat_id', 'channel_id', 'thread_id'):
        value = kwargs.get(key)
        if value:
            return str(value)
    source = kwargs.get('source')
    if source is not None:
        chat_id = getattr(source, 'chat_id', None)
        if chat_id:
            return str(chat_id)
    return None


def _extract_thread_id(**kwargs: Any) -> str | None:
    for key in ('thread_id',):
        value = kwargs.get(key)
        if value:
            return str(value)
    source = kwargs.get('source')
    if source is not None:
        thread_id = getattr(source, 'thread_id', None)
        if thread_id:
            return str(thread_id)
    return None


def _render_plan_context(plan) -> str | None:
    if plan.should_ignore:
        return None
    if plan.should_ask_for_clarification:
        names = ', '.join(plan.candidate_projects)
        return (
            f"[discord-dispatch-extension] Routing is ambiguous. "
            f"Ask the user which project to use. Candidates: {names}."
        )
    if plan.should_handle_in_project_channel:
        return (
            f"[discord-dispatch-extension] Project-scoped channel chat. "
            f"project_key={plan.project_key}, channel={plan.target_channel_id}, workdir_hint={plan.workdir_hint}. "
            f"Stay within this bound project scope."
        )
    if plan.should_create_thread_in_project_channel:
        return (
            f"[discord-dispatch-extension] Create or continue work in a project thread. "
            f"project_key={plan.project_key}, parent_channel={plan.target_channel_id}, "
            f"task_title={plan.task_title}, workdir_hint={plan.workdir_hint}. "
            f"Use Hermes native Discord thread behavior if available; otherwise ask the user to continue in the appropriate project thread."
        )
    if plan.should_resume_existing_thread:
        return (
            f"[discord-dispatch-extension] Resume existing thread. "
            f"project_key={plan.project_key}, parent_channel={plan.target_channel_id}, thread_id={plan.target_thread_id}, "
            f"task_title={plan.task_title}, workdir_hint={plan.workdir_hint}."
        )
    if plan.should_fork_existing_thread:
        return (
            f"[discord-dispatch-extension] Fork existing thread into a new child session. "
            f"project_key={plan.project_key}, parent_channel={plan.target_channel_id}, source_thread_id={plan.source_thread_id}, "
            f"task_title={plan.task_title}, workdir_hint={plan.workdir_hint}."
        )
    return None


def pre_llm_call(**kwargs: Any):
    ext = _get_extension()
    if ext is None:
        return None
    platform = str(kwargs.get('platform') or '')
    if platform and platform != 'discord':
        return None

    user_message = str(kwargs.get('user_message') or '')
    channel_id = _extract_channel_id(**kwargs)
    thread_id = _extract_thread_id(**kwargs)
    context = HermesMessageContext(channel_id=str(channel_id or ''), thread_id=thread_id)
    message = HermesMessage(message_id='plugin-pre-llm', content=user_message, author_id=str(kwargs.get('sender_id') or ''))

    # Keep extension decision available for direct Hermes-facing consumers.
    _ = ext.decide_extension_action(message, context)

    runner = build_local_workflow_runner(ext)
    plan = runner.plan(DispatchRequest(channel_id=str(channel_id or ''), author_id=str(kwargs.get('sender_id') or ''), message=user_message, thread_id=thread_id))
    rendered = _render_plan_context(plan)
    if not rendered:
        return None
    return {'context': rendered}


def on_session_start(**kwargs: Any):
    return None


def on_session_end(**kwargs: Any):
    return None


def register(ctx):
    ctx.register_hook('pre_llm_call', pre_llm_call)
    ctx.register_hook('on_session_start', on_session_start)
    ctx.register_hook('on_session_end', on_session_end)
