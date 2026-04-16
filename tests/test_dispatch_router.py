from __future__ import annotations

from pathlib import Path

try:
    from hermes_discord_agent_sync.config_models import DispatchConfig, ProjectChannelBinding
    from hermes_discord_agent_sync.dispatch_router import DispatchRouter
except ImportError:  # pragma: no cover - compatibility fallback during package transition
    from src.config_models import DispatchConfig, ProjectChannelBinding
    from src.dispatch_router import DispatchRouter


def make_binding(project_key: str, *, channel_name: str | None = None) -> ProjectChannelBinding:
    return ProjectChannelBinding(
        channel_id=f"channel-{project_key}",
        project_key=project_key,
        project_dir=Path(f"/tmp/{project_key}"),
        channel_name=channel_name,
    )


def make_router(
    *bindings: ProjectChannelBinding,
    default_project_key: str | None = None,
    prompt_on_ambiguous_project: bool = True,
) -> DispatchRouter:
    return DispatchRouter(
        DispatchConfig(
            dispatch_channel_id="dispatch",
            prompt_on_ambiguous_project=prompt_on_ambiguous_project,
            default_project_key=default_project_key,
            project_channels=list(bindings),
        )
    )


def test_resolve_project_matches_unique_project_key() -> None:
    alpha = make_binding("alpha", channel_name="alpha-room")
    beta = make_binding("beta", channel_name="beta-room")
    router = make_router(alpha, beta)

    decision = router.resolve_project("Please route this to ALPHA for triage.")

    assert decision.project == alpha
    assert decision.reason == "matched_project_key"
    assert decision.needs_clarification is False
    assert decision.matches == [alpha]


def test_resolve_project_matches_unique_channel_name() -> None:
    alpha = make_binding("alpha", channel_name="alpha-room")
    beta = make_binding("beta", channel_name="beta-room")
    router = make_router(alpha, beta)

    decision = router.resolve_project("Please send this to Beta-Room today.")

    assert decision.project == beta
    assert decision.reason == "matched_channel_name"
    assert decision.needs_clarification is False
    assert decision.matches == [beta]


def test_resolve_project_reports_ambiguous_project_key_matches() -> None:
    alpha = make_binding("alpha")
    beta = make_binding("beta")
    router = make_router(alpha, beta)

    decision = router.resolve_project("Route this to alpha and beta immediately.")

    assert decision.project is None
    assert decision.reason == "ambiguous_project"
    assert decision.needs_clarification is True
    assert decision.matches == [alpha, beta]


def test_resolve_project_reports_ambiguous_channel_name_matches_without_prompt() -> None:
    alpha = make_binding("alpha", channel_name="ops")
    beta = make_binding("beta", channel_name="op")
    router = make_router(alpha, beta, prompt_on_ambiguous_project=False)

    decision = router.resolve_project("Please route this to ops.")

    assert decision.project is None
    assert decision.reason == "ambiguous_project"
    assert decision.needs_clarification is False
    assert decision.matches == [alpha, beta]


def test_resolve_project_falls_back_to_default_project_case_insensitively() -> None:
    alpha = make_binding("alpha")
    beta = make_binding("beta")
    router = make_router(alpha, beta, default_project_key="ALPHA")

    decision = router.resolve_project("No explicit routing hints here.")

    assert decision.project == alpha
    assert decision.reason == "default_project"
    assert decision.needs_clarification is False
    assert decision.matches == [alpha]


def test_resolve_project_reports_no_match_without_default() -> None:
    alpha = make_binding("alpha", channel_name="alpha-room")
    beta = make_binding("beta", channel_name="beta-room")
    router = make_router(alpha, beta)

    decision = router.resolve_project("No project reference is present.")

    assert decision.project is None
    assert decision.reason == "no_project_match"
    assert decision.needs_clarification is True
    assert decision.matches == []
