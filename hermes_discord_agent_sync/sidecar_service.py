from __future__ import annotations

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
                )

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
                )

        return DispatchResponse(action='ignore', reason='no_project_match')
