from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .binding_store import BindingStore
from .hermes_extension import HermesDiscordProjectExtension
from .integration_types import HermesExtensionDecision
from .project_registry import ProjectRegistry
from .sidecar_models import DispatchRequest, DispatchResponse
from .sidecar_service import SidecarService
from .workdir_strategy import resolve_workdir_hint


@dataclass(slots=True)
class LocalWorkflowPlan:
    action: str
    reason: str
    project_key: Optional[str] = None
    target_channel_id: Optional[str] = None
    target_thread_id: Optional[str] = None
    source_thread_id: Optional[str] = None
    task_title: Optional[str] = None
    workdir_hint: Optional[Path] = None
    candidate_projects: list[str] = field(default_factory=list)
    candidate_threads: list[str] = field(default_factory=list)

    @property
    def should_ignore(self) -> bool:
        return self.action == 'ignore'

    @property
    def should_ask_for_clarification(self) -> bool:
        return self.action == 'ask_for_clarification'

    @property
    def should_handle_in_project_channel(self) -> bool:
        return self.action == 'handle_in_project_channel'

    @property
    def should_create_thread_in_project_channel(self) -> bool:
        return self.action == 'create_thread_in_project_channel'

    @property
    def should_resume_existing_thread(self) -> bool:
        return self.action == 'resume_existing_thread'

    @property
    def should_fork_existing_thread(self) -> bool:
        return self.action == 'fork_existing_thread'


class LocalWorkflowRunner:
    def __init__(self, sidecar_service: SidecarService) -> None:
        self.sidecar_service = sidecar_service

    @classmethod
    def from_components(cls, project_registry: ProjectRegistry, binding_store: BindingStore) -> LocalWorkflowRunner:
        return cls(SidecarService(project_registry=project_registry, binding_store=binding_store))

    def plan(self, request: DispatchRequest) -> LocalWorkflowPlan:
        response = self.sidecar_service.resolve_dispatch(request)
        return self.plan_from_sidecar_response(response)

    def plan_from_sidecar_response(self, response: DispatchResponse) -> LocalWorkflowPlan:
        workdir_hint = Path(response.scope_project_dir) if response.scope_project_dir else None

        if response.action == 'ignore':
            return LocalWorkflowPlan(action='ignore', reason=response.reason)

        if response.action == 'clarify':
            return LocalWorkflowPlan(
                action='ask_for_clarification',
                reason=response.reason,
                candidate_projects=response.candidate_projects.copy(),
            )

        if response.action == 'project_chat':
            return LocalWorkflowPlan(
                action='handle_in_project_channel',
                reason=response.reason,
                project_key=response.project_key,
                target_channel_id=response.parent_channel_id,
                workdir_hint=workdir_hint,
                candidate_projects=response.candidate_projects.copy(),
            )

        if response.action == 'create_thread':
            return LocalWorkflowPlan(
                action='create_thread_in_project_channel',
                reason=response.reason,
                project_key=response.project_key,
                target_channel_id=response.parent_channel_id,
                task_title=response.task_title,
                workdir_hint=workdir_hint,
                candidate_projects=response.candidate_projects.copy(),
            )

        if response.action == 'resume_thread':
            target_thread_id = response.candidate_threads[0] if response.candidate_threads else None
            return LocalWorkflowPlan(
                action='resume_existing_thread',
                reason=response.reason,
                project_key=response.project_key,
                target_channel_id=response.parent_channel_id,
                target_thread_id=target_thread_id,
                task_title=response.task_title,
                workdir_hint=workdir_hint,
                candidate_threads=response.candidate_threads.copy(),
            )

        if response.action == 'fork_thread':
            source_thread_id = response.forked_from_thread_id
            if source_thread_id is None and response.candidate_threads:
                source_thread_id = response.candidate_threads[0]
            return LocalWorkflowPlan(
                action='fork_existing_thread',
                reason=response.reason,
                project_key=response.project_key,
                target_channel_id=response.parent_channel_id,
                source_thread_id=source_thread_id,
                task_title=response.task_title,
                workdir_hint=workdir_hint,
                candidate_threads=response.candidate_threads.copy(),
            )

        raise ValueError(f'Unsupported sidecar action: {response.action}')


def plan_from_extension_decision(decision: HermesExtensionDecision) -> LocalWorkflowPlan:
    if decision.action == 'ignore':
        return LocalWorkflowPlan(action='ignore', reason=decision.reason)

    if decision.action == 'ask_user_for_clarification':
        candidate_projects = [match.project_key for match in decision.clarification_matches]
        return LocalWorkflowPlan(
            action='ask_for_clarification',
            reason=decision.reason,
            candidate_projects=candidate_projects,
        )

    if decision.action == 'create_thread':
        target_channel_id = decision.project.channel_id if decision.project is not None else None
        return LocalWorkflowPlan(
            action='create_thread_in_project_channel',
            reason=decision.reason,
            project_key=decision.project.project_key if decision.project is not None else None,
            target_channel_id=target_channel_id,
            task_title=decision.task_title,
            workdir_hint=decision.workdir_hint,
        )

    if decision.action == 'resume_thread':
        binding = decision.binding
        return LocalWorkflowPlan(
            action='resume_existing_thread',
            reason=decision.reason,
            project_key=binding.project_key if binding is not None else None,
            target_channel_id=binding.parent_channel_id if binding is not None else None,
            target_thread_id=binding.thread_id if binding is not None else None,
            task_title=binding.task_title if binding is not None else None,
            workdir_hint=decision.workdir_hint or resolve_workdir_hint(thread_binding=binding),
            candidate_threads=[binding.thread_id] if binding is not None else [],
        )

    raise ValueError(f'Unsupported extension action: {decision.action}')


def build_local_workflow_runner(extension: HermesDiscordProjectExtension) -> LocalWorkflowRunner:
    return LocalWorkflowRunner.from_components(
        project_registry=ProjectRegistry(extension.config),
        binding_store=extension.bindings,
    )
