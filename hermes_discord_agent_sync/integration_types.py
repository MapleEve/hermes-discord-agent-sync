from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .binding_store import ThreadBindingRecord
from .config_models import ProjectChannelBinding
from .dispatch_router import DispatchDecision


@dataclass(slots=True)
class HermesMessage:
    message_id: str
    content: str
    author_id: Optional[str] = None


@dataclass(slots=True)
class HermesMessageContext:
    channel_id: str
    thread_id: Optional[str] = None
    parent_channel_id: Optional[str] = None

    @property
    def is_thread(self) -> bool:
        return self.thread_id is not None


@dataclass(slots=True)
class HermesExtensionDecision:
    action: str
    reason: str
    task_title: Optional[str] = None
    project: Optional[ProjectChannelBinding] = None
    binding: Optional[ThreadBindingRecord] = None
    dispatch: Optional[DispatchDecision] = None
    clarification_matches: list[ProjectChannelBinding] = field(default_factory=list)
    workdir_hint: Optional[Path] = None

    @classmethod
    def ignore(
        cls,
        *,
        reason: str,
        dispatch: Optional[DispatchDecision] = None,
        clarification_matches: Optional[list[ProjectChannelBinding]] = None,
    ) -> HermesExtensionDecision:
        return cls(
            action='ignore',
            reason=reason,
            dispatch=dispatch,
            clarification_matches=list(clarification_matches or []),
        )

    @classmethod
    def ask_user_for_clarification(
        cls,
        *,
        reason: str,
        dispatch: DispatchDecision,
    ) -> HermesExtensionDecision:
        return cls(
            action='ask_user_for_clarification',
            reason=reason,
            dispatch=dispatch,
            clarification_matches=dispatch.matches.copy(),
        )

    @classmethod
    def create_thread(
        cls,
        *,
        reason: str,
        task_title: str,
        project: ProjectChannelBinding,
        dispatch: DispatchDecision,
    ) -> HermesExtensionDecision:
        return cls(
            action='create_thread',
            reason=reason,
            task_title=task_title,
            project=project,
            dispatch=dispatch,
        )

    @classmethod
    def resume_thread(
        cls,
        *,
        reason: str,
        binding: ThreadBindingRecord,
    ) -> HermesExtensionDecision:
        return cls(
            action='resume_thread',
            reason=reason,
            binding=binding,
        )

    @property
    def should_ignore(self) -> bool:
        return self.action == 'ignore'

    @property
    def should_ask_user_for_clarification(self) -> bool:
        return self.action == 'ask_user_for_clarification'

    @property
    def should_create_thread(self) -> bool:
        return self.action == 'create_thread'

    @property
    def should_resume_thread(self) -> bool:
        return self.action == 'resume_thread'
