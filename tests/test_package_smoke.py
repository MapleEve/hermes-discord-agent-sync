from __future__ import annotations

from pathlib import Path

from src.config_models import DispatchConfig, ProjectChannelBinding
from src.hermes_extension import HermesDiscordProjectExtension


def test_extension_routes_default_project(tmp_path: Path) -> None:
    config = DispatchConfig(
        dispatch_channel_id="dispatch",
        default_project_key="alpha",
        project_channels=[
            ProjectChannelBinding(
                channel_id="1",
                project_key="alpha",
                project_dir=tmp_path,
                channel_name="alpha-room",
            )
        ],
    )

    extension = HermesDiscordProjectExtension(config=config, state_dir=tmp_path)
    decision = extension.route_dispatch_message("route this task")

    assert decision.project is not None
    assert decision.project.project_key == "alpha"
    assert decision.reason == "default_project"
