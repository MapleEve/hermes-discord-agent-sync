from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

PLUGIN_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PLUGIN_DIR.parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from hermes_discord_agent_sync.hermes_extension import HermesDiscordProjectExtension
from hermes_discord_agent_sync.integration_types import HermesMessage, HermesMessageContext
from hermes_discord_agent_sync.local_debug import load_local_extension, render_plan_context
from hermes_discord_agent_sync.sidecar_models import DispatchRequest
from hermes_discord_agent_sync.workflow_runner import build_local_workflow_runner

_EXTENSION = None
_render_plan_context = render_plan_context


def _build_extension() -> HermesDiscordProjectExtension | None:
    try:
        extension, _ = load_local_extension(PROJECT_ROOT)
    except Exception:
        return None
    return extension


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

    _ = ext.decide_extension_action(message, context)

    runner = build_local_workflow_runner(ext)
    plan = runner.plan(
        DispatchRequest(
            channel_id=str(channel_id or ''),
            author_id=str(kwargs.get('sender_id') or ''),
            message=user_message,
            thread_id=thread_id,
        )
    )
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
