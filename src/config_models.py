from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Optional


_REQUIRED_FIELDS = object()


def _require_string(data: Mapping[str, Any], field_name: str) -> str:
    value = data.get(field_name, _REQUIRED_FIELDS)
    if value is _REQUIRED_FIELDS or not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} is required")
    return value


@dataclass(slots=True)
class ProjectChannelBinding:
    channel_id: str
    project_key: str
    project_dir: Path
    channel_name: Optional[str] = None
    category_id: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ProjectChannelBinding:
        if not isinstance(data, Mapping):
            raise ValueError('project channel binding must be an object')

        project_dir_value = _require_string(data, 'project_dir')
        return cls(
            channel_id=_require_string(data, 'channel_id'),
            project_key=_require_string(data, 'project_key'),
            project_dir=Path(project_dir_value),
            channel_name=data.get('channel_name'),
            category_id=data.get('category_id'),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            'channel_id': self.channel_id,
            'project_key': self.project_key,
            'project_dir': str(self.project_dir),
            'channel_name': self.channel_name,
            'category_id': self.category_id,
        }


@dataclass(slots=True)
class DispatchConfig:
    dispatch_channel_id: str
    prompt_on_ambiguous_project: bool = True
    default_project_key: Optional[str] = None
    project_channels: list[ProjectChannelBinding] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DispatchConfig:
        if not isinstance(data, Mapping):
            raise ValueError('dispatch config must be an object')

        project_channels = data.get('project_channels', [])
        if project_channels is None:
            project_channels = []
        if not isinstance(project_channels, list):
            raise ValueError('project_channels must be a list')

        return cls(
            dispatch_channel_id=_require_string(data, 'dispatch_channel_id'),
            prompt_on_ambiguous_project=data.get('prompt_on_ambiguous_project', True),
            default_project_key=data.get('default_project_key'),
            project_channels=[ProjectChannelBinding.from_dict(item) for item in project_channels],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            'dispatch_channel_id': self.dispatch_channel_id,
            'prompt_on_ambiguous_project': self.prompt_on_ambiguous_project,
            'default_project_key': self.default_project_key,
            'project_channels': [binding.to_dict() for binding in self.project_channels],
        }
