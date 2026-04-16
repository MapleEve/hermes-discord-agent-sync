"""Hermes-first extension entrypoints.

This module is intentionally framework-light.
It defines the behavior we want to hook into Hermes native Discord handling:
- dispatch-channel intake
- project-channel selection
- thread binding persistence
- project_dir lookup for later tool/workdir injection
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .binding_store import BindingStore, ThreadBindingRecord
from .config_models import DispatchConfig, ProjectChannelBinding
from .dispatch_router import DispatchRouter
from .integration_types import HermesExtensionDecision, HermesMessage, HermesMessageContext
from .thread_service import ThreadWorkflowDecision, ThreadWorkflowService
from .workdir_strategy import resolve_workdir_hint


class HermesDiscordProjectExtension:
    def __init__(self, config: DispatchConfig, state_dir: Path) -> None:
        self.config = config
        self.router = DispatchRouter(config)
        self.bindings = BindingStore(state_dir / 'thread_bindings.json')
        self.thread_service = ThreadWorkflowService(config=config, bindings=self.bindings)

    @staticmethod
    def _default_task_title(text: str) -> str:
        normalized = ' '.join((text or '').split())
        return normalized or 'Discord task'

    def route_dispatch_message(self, text: str):
        return self.router.resolve_project(text)

    def lookup_thread_binding(self, thread_id: str) -> Optional[ThreadBindingRecord]:
        return self.bindings.get(str(thread_id))

    def get_project_dir_for_thread(self, thread_id: str) -> Optional[Path]:
        return self.thread_service.get_project_dir_for_thread(thread_id)

    def decide_extension_action(
        self,
        message: HermesMessage,
        context: HermesMessageContext,
        *,
        task_title: Optional[str] = None,
    ) -> HermesExtensionDecision:
        if context.is_thread:
            binding = self.lookup_thread_binding(context.thread_id)
            if binding is None:
                return HermesExtensionDecision.ignore(reason='thread_binding_not_found')
            decision = HermesExtensionDecision.resume_thread(reason='thread_binding_found', binding=binding)
            decision.workdir_hint = resolve_workdir_hint(thread_binding=binding)
            return decision

        if str(context.channel_id) != self.config.dispatch_channel_id:
            return HermesExtensionDecision.ignore(reason='channel_not_handled')

        dispatch = self.route_dispatch_message(message.content)
        if dispatch.project is None:
            if dispatch.needs_clarification:
                return HermesExtensionDecision.ask_user_for_clarification(
                    reason=dispatch.reason,
                    dispatch=dispatch,
                )
            return HermesExtensionDecision.ignore(
                reason=dispatch.reason,
                dispatch=dispatch,
                clarification_matches=dispatch.matches,
            )

        decision = HermesExtensionDecision.create_thread(
            reason=dispatch.reason,
            task_title=task_title or self._default_task_title(message.content),
            project=dispatch.project,
            dispatch=dispatch,
        )
        decision.workdir_hint = resolve_workdir_hint(project=dispatch.project)
        return decision

    def create_thread_binding(
        self,
        thread_id: str,
        task_title: str,
        *,
        project: ProjectChannelBinding,
        session_key: Optional[str] = None,
    ) -> ThreadBindingRecord:
        return self.thread_service.create_binding_record(
            thread_id=thread_id,
            task_title=task_title,
            project=project,
            session_key=session_key,
        )

    def create_thread_binding_from_parent(
        self,
        thread_id: str,
        parent_channel_id: str,
        task_title: str,
        *,
        session_key: Optional[str] = None,
    ) -> ThreadBindingRecord:
        return self.thread_service.create_binding_record_from_parent(
            thread_id=thread_id,
            parent_channel_id=parent_channel_id,
            task_title=task_title,
            session_key=session_key,
        )

    def plan_thread_workflow(
        self,
        thread_id: str,
        task_title: str,
        *,
        parent_channel_id: Optional[str] = None,
        project: Optional[ProjectChannelBinding] = None,
        session_key: Optional[str] = None,
    ) -> ThreadWorkflowDecision:
        return self.thread_service.plan_thread_workflow(
            thread_id=thread_id,
            task_title=task_title,
            parent_channel_id=parent_channel_id,
            project=project,
            session_key=session_key,
        )
