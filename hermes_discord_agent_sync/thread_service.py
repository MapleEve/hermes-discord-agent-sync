from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .binding_store import BindingStore, ThreadBindingRecord
from .config_models import DispatchConfig, ProjectChannelBinding


@dataclass(slots=True)
class ThreadWorkflowDecision:
    action: str
    binding: ThreadBindingRecord
    existing_binding: Optional[ThreadBindingRecord] = None

    @property
    def should_create_thread(self) -> bool:
        return self.action == 'create_thread'

    @property
    def should_resume_thread(self) -> bool:
        return self.action == 'resume_thread'


class ThreadWorkflowService:
    def __init__(self, config: DispatchConfig, bindings: BindingStore) -> None:
        self.config = config
        self.bindings = bindings

    def resolve_parent_project(self, parent_channel_id: str) -> ProjectChannelBinding:
        normalized_parent_channel_id = str(parent_channel_id)
        for binding in self.config.project_channels:
            if binding.channel_id == normalized_parent_channel_id:
                return binding
        raise ValueError(f'No project channel binding found for parent channel {normalized_parent_channel_id}')

    def create_binding_record(
        self,
        thread_id: str,
        task_title: str,
        *,
        project: ProjectChannelBinding,
        session_key: Optional[str] = None,
    ) -> ThreadBindingRecord:
        return ThreadBindingRecord(
            thread_id=str(thread_id),
            parent_channel_id=project.channel_id,
            project_key=project.project_key,
            project_dir=str(project.project_dir),
            task_title=task_title,
            session_key=session_key,
        )

    def create_binding_record_from_parent(
        self,
        thread_id: str,
        parent_channel_id: str,
        task_title: str,
        *,
        session_key: Optional[str] = None,
    ) -> ThreadBindingRecord:
        project = self.resolve_parent_project(parent_channel_id)
        return self.create_binding_record(
            thread_id=thread_id,
            task_title=task_title,
            project=project,
            session_key=session_key,
        )

    def get_project_dir_for_thread(self, thread_id: str) -> Optional[Path]:
        binding = self.bindings.get(str(thread_id))
        if binding is None:
            return None
        return Path(binding.project_dir)

    def plan_thread_workflow(
        self,
        thread_id: str,
        task_title: str,
        *,
        parent_channel_id: Optional[str] = None,
        project: Optional[ProjectChannelBinding] = None,
        session_key: Optional[str] = None,
    ) -> ThreadWorkflowDecision:
        normalized_thread_id = str(thread_id)
        existing_binding = self.bindings.get(normalized_thread_id)
        if existing_binding is not None:
            return ThreadWorkflowDecision(
                action='resume_thread',
                binding=existing_binding,
                existing_binding=existing_binding,
            )

        if project is None:
            if parent_channel_id is None:
                raise ValueError('project or parent_channel_id is required to create a thread binding')
            binding = self.create_binding_record_from_parent(
                thread_id=normalized_thread_id,
                parent_channel_id=parent_channel_id,
                task_title=task_title,
                session_key=session_key,
            )
        else:
            binding = self.create_binding_record(
                thread_id=normalized_thread_id,
                task_title=task_title,
                project=project,
                session_key=session_key,
            )

        self.bindings.put(binding)
        return ThreadWorkflowDecision(action='create_thread', binding=binding)
