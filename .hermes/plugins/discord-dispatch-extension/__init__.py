from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from hermes_discord_agent_sync.config_loader import load_dispatch_config
from hermes_discord_agent_sync.env_tools import load_dotenv_file, merge_env, resolve_state_dir
from hermes_discord_agent_sync.hermes_extension import HermesDiscordProjectExtension
from hermes_discord_agent_sync.integration_types import HermesMessage, HermesMessageContext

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
    decision = ext.decide_extension_action(message, context)

    if decision.should_create_thread and decision.project is not None:
        return {
            'context': (
                f"[discord-dispatch-extension] Dispatch intent detected. "
                f"Project={decision.project.project_key}, parent_channel={decision.project.channel_id}, "
                f"suggested_task_title={decision.task_title}. "
                f"Use Hermes native Discord thread behavior if available; otherwise ask user to continue in the proper project thread."
            )
        }
    if decision.should_resume_thread and decision.binding is not None:
        return {
            'context': (
                f"[discord-dispatch-extension] Existing thread binding found. "
                f"project_key={decision.binding.project_key}, project_dir={decision.binding.project_dir}."
            )
        }
    if decision.should_ask_user_for_clarification:
        names = ', '.join(binding.project_key for binding in decision.clarification_matches)
        return {
            'context': (
                f"[discord-dispatch-extension] Project routing is ambiguous. "
                f"Ask the user which project to use. Candidates: {names}."
            )
        }
    return None


def on_session_start(**kwargs: Any):
    return None


def on_session_end(**kwargs: Any):
    return None


def register(ctx):
    ctx.register_hook('pre_llm_call', pre_llm_call)
    ctx.register_hook('on_session_start', on_session_start)
    ctx.register_hook('on_session_end', on_session_end)
