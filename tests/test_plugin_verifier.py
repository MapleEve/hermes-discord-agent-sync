from __future__ import annotations

from pathlib import Path

from hermes_discord_agent_sync.plugin_verifier import format_project_plugin_report, verify_project_plugin


def _write_repo_setup(repo_root: Path, *, include_flag: bool) -> None:
    plugin_dir = repo_root / '.hermes' / 'plugins' / 'discord-dispatch-extension'
    plugin_dir.mkdir(parents=True, exist_ok=True)
    (plugin_dir / '__init__.py').write_text('# plugin\n', encoding='utf-8')
    (plugin_dir / 'plugin.yaml').write_text('name: discord-dispatch-extension\n', encoding='utf-8')
    (repo_root / 'config').mkdir(parents=True, exist_ok=True)
    env_lines = [
        'DISPATCH_CHANNEL_ID=dispatch',
        'PROJECT_ALPHA_CHANNEL_ID=11',
        'HDS_STATE_DIR=.local/state',
    ]
    if include_flag:
        env_lines.append('HERMES_ENABLE_PROJECT_PLUGINS=true')
    (repo_root / '.env.local').write_text('\n'.join(env_lines) + '\n', encoding='utf-8')
    (repo_root / 'config' / 'dispatch.local.json').write_text(
        '{\n'
        '  "dispatch_channel_id": "${DISPATCH_CHANNEL_ID}",\n'
        '  "project_channels": [\n'
        '    {\n'
        '      "channel_id": "${PROJECT_ALPHA_CHANNEL_ID}",\n'
        '      "project_key": "alpha",\n'
        '      "project_dir": "/tmp/alpha-worktree"\n'
        '    }\n'
        '  ]\n'
        '}\n',
        encoding='utf-8',
    )


def test_verify_project_plugin_reports_ready_when_local_setup_is_complete(tmp_path: Path) -> None:
    _write_repo_setup(tmp_path, include_flag=True)

    report = verify_project_plugin(tmp_path, environ={})
    rendered = format_project_plugin_report(report)

    assert report.ready is True
    assert '[ok] .env.local: found' in rendered
    assert '[ok] HERMES_ENABLE_PROJECT_PLUGINS: enabled (true)' in rendered


def test_verify_project_plugin_reports_missing_enable_flag(tmp_path: Path) -> None:
    _write_repo_setup(tmp_path, include_flag=False)

    report = verify_project_plugin(tmp_path, environ={})
    rendered = format_project_plugin_report(report)

    assert report.ready is False
    assert '[fail] HERMES_ENABLE_PROJECT_PLUGINS: disabled or unset; export HERMES_ENABLE_PROJECT_PLUGINS=true' in rendered
