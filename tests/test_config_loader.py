from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.config_loader import load_dispatch_config
from src.config_models import DispatchConfig, ProjectChannelBinding


def test_load_dispatch_config_valid_file(tmp_path: Path) -> None:
    config_path = tmp_path / 'dispatch.json'
    config_path.write_text(
        json.dumps(
            {
                'dispatch_channel_id': 'dispatch',
                'prompt_on_ambiguous_project': False,
                'default_project_key': 'alpha',
                'project_channels': [
                    {
                        'channel_id': '123',
                        'project_key': 'alpha',
                        'project_dir': str(tmp_path / 'alpha'),
                        'channel_name': 'alpha-room',
                        'category_id': 'cat-1',
                    }
                ],
            }
        ),
        encoding='utf-8',
    )

    config = load_dispatch_config(config_path)

    assert config == DispatchConfig(
        dispatch_channel_id='dispatch',
        prompt_on_ambiguous_project=False,
        default_project_key='alpha',
        project_channels=[
            ProjectChannelBinding(
                channel_id='123',
                project_key='alpha',
                project_dir=tmp_path / 'alpha',
                channel_name='alpha-room',
                category_id='cat-1',
            )
        ],
    )
    assert isinstance(config.project_channels[0].project_dir, Path)
    assert config.to_dict()['project_channels'][0]['project_dir'] == str(tmp_path / 'alpha')


def test_load_dispatch_config_missing_required_fields(tmp_path: Path) -> None:
    config_path = tmp_path / 'dispatch.json'
    config_path.write_text(
        json.dumps(
            {
                'dispatch_channel_id': 'dispatch',
                'project_channels': [
                    {
                        'channel_id': '123',
                        'project_key': 'alpha',
                    }
                ],
            }
        ),
        encoding='utf-8',
    )

    with pytest.raises(ValueError, match='project_dir is required'):
        load_dispatch_config(config_path)


def test_load_dispatch_config_applies_defaults(tmp_path: Path) -> None:
    config_path = tmp_path / 'dispatch.json'
    config_path.write_text(json.dumps({'dispatch_channel_id': 'dispatch'}), encoding='utf-8')

    config = load_dispatch_config(config_path)

    assert config.dispatch_channel_id == 'dispatch'
    assert config.prompt_on_ambiguous_project is True
    assert config.default_project_key is None
    assert config.project_channels == []
    assert config.to_dict() == {
        'dispatch_channel_id': 'dispatch',
        'prompt_on_ambiguous_project': True,
        'default_project_key': None,
        'project_channels': [],
    }
