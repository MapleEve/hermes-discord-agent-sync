from __future__ import annotations

import re

from .binding_store import BindingStore
from .project_registry import ProjectRegistry
from .sidecar_models import DispatchRequest, DispatchResponse


class SidecarService:
    def __init__(self, project_registry: ProjectRegistry, binding_store: BindingStore) -> None:
        self.project_registry = project_registry
        self.binding_store = binding_store

    @staticmethod
    def _default_task_title(message: str) -> str:
        normalized = ' '.join((message or '').split())
        return normalized[:80] if normalized else 'Discord task'

    @staticmethod
    def _resume_target(message: str) -> str | None:
        match = re.match(r'^/resume\s+(\S+)', (message or '').strip(), re.IGNORECASE)
        return match.group(1) if match else None

    @staticmethod
    def _fork_target(message: str) -> tuple[str, str] | None:
        match = re.match(r'^/fork\s+(\S+)(?:\s+(.*))?$', (message or '').strip(), re.IGNORECASE)
        if not match:
            return None
        return match.group(1), (match.group(2) or '').strip()

    @staticmethod
    def _is_new_session_request(message: str) -> bool:
        return bool(re.match(r'^/new(?:\s+|$)', (message or '').strip(), re.IGNORECASE))

    def _dispatch_from_global_channel(self, request: DispatchRequest) -> DispatchResponse:
        matches = self.project_registry.candidate_matches(request.message)
        if len(matches) == 1:
            match = matches[0]
            return DispatchResponse(
                action='create_thread',
                reason='matched_project',
                project_key=match.project_key,
                parent_channel_id=match.channel_id,
                task_title=self._default_task_title(request.message),
                candidate_projects=[match.project_key],
                scope_project_dir=str(match.project_dir),
            )
        if len(matches) > 1:
            return DispatchResponse(
                action='clarify',
                reason='ambiguous_project',
                candidate_projects=[m.project_key for m in matches],
            )

        default_key = self.project_registry.config.default_project_key
        if default_key:
            record = self.project_registry.get_by_project_key(default_key)
            if record is not None:
                return DispatchResponse(
                    action='create_thread',
                    reason='default_project',
                    project_key=record.project_key,
                    parent_channel_id=record.channel_id,
                    task_title=self._default_task_title(request.message),
                    candidate_projects=[record.project_key],
                    scope_project_dir=str(record.project_dir),
                )

        return DispatchResponse(action='ignore', reason='no_project_match')

    def _dispatch_from_project_channel(self, request: DispatchRequest):
        project = self.project_registry.get_by_channel_id(request.channel_id)
        if project is None:
            return None

        resume_thread_id = self._resume_target(request.message)
        if resume_thread_id:
            binding = self.binding_store.get(resume_thread_id)
            if binding is not None and binding.parent_channel_id == project.channel_id:
                return DispatchResponse(
                    action='resume_thread',
                    reason='project_channel_resume',
                    project_key=binding.project_key,
                    parent_channel_id=binding.parent_channel_id,
                    task_title=binding.task_title,
                    candidate_threads=[binding.thread_id],
                    scope_project_dir=binding.project_dir,
                )

        fork = self._fork_target(request.message)
        if fork:
            source_thread_id, fork_tail = fork
            binding = self.binding_store.get(source_thread_id)
            if binding is not None and binding.parent_channel_id == project.channel_id:
                return DispatchResponse(
                    action='fork_thread',
                    reason='project_channel_fork',
                    project_key=project.project_key,
                    parent_channel_id=project.channel_id,
                    task_title=self._default_task_title(fork_tail or request.message),
                    candidate_threads=[binding.thread_id],
                    scope_project_dir=str(project.project_dir),
                    forked_from_thread_id=binding.thread_id,
                )

        if self._is_new_session_request(request.message):
            return DispatchResponse(
                action='create_thread',
                reason='project_channel_new_session',
                project_key=project.project_key,
                parent_channel_id=project.channel_id,
                task_title=self._default_task_title(request.message),
                candidate_projects=[project.project_key],
                scope_project_dir=str(project.project_dir),
            )

        return DispatchResponse(
            action='project_chat',
            reason='project_channel_scoped_chat',
            project_key=project.project_key,
            parent_channel_id=project.channel_id,
            candidate_projects=[project.project_key],
            scope_project_dir=str(project.project_dir),
        )

    def resolve_dispatch(self, request: DispatchRequest) -> DispatchResponse:
        if request.thread_id:
            binding = self.binding_store.get(request.thread_id)
            if binding is not None:
                return DispatchResponse(
                    action='resume_thread',
                    reason='existing_thread_binding',
                    project_key=binding.project_key,
                    parent_channel_id=binding.parent_channel_id,
                    task_title=binding.task_title,
                    candidate_threads=[binding.thread_id],
                    scope_project_dir=binding.project_dir,
                )

        project_channel_result = self._dispatch_from_project_channel(request)
        if project_channel_result is not None:
            return project_channel_result

        return self._dispatch_from_global_channel(request)
