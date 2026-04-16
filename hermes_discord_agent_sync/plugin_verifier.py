from __future__ import annotations

import argparse
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from .local_debug import LocalSetupError, load_dispatch_config_with_env, resolve_local_runtime_paths


@dataclass(slots=True)
class VerificationCheck:
    name: str
    ok: bool
    detail: str


@dataclass(slots=True)
class ProjectPluginVerificationReport:
    repo_root: Path
    env_file: Path
    config_path: Path
    plugin_dir: Path
    ready: bool
    checks: list[VerificationCheck] = field(default_factory=list)


PLUGIN_RELATIVE_DIR = Path('.hermes/plugins/discord-dispatch-extension')


def _bool_env(value: str | None) -> bool:
    return str(value or '').strip().lower() in {'1', 'true', 'yes', 'on'}


def verify_project_plugin(
    repo_root: str | Path = '.',
    *,
    env_file: str | Path | None = None,
    config_path: str | Path | None = None,
    environ: dict[str, str] | None = None,
) -> ProjectPluginVerificationReport:
    runtime_paths = resolve_local_runtime_paths(
        repo_root,
        env_file=env_file,
        config_path=config_path,
        environ=environ or os.environ,
    )
    plugin_dir = runtime_paths.repo_root / PLUGIN_RELATIVE_DIR
    checks: list[VerificationCheck] = []

    checks.append(
        VerificationCheck(
            name='.env.local',
            ok=runtime_paths.env_file.exists(),
            detail='found' if runtime_paths.env_file.exists() else f'missing: {runtime_paths.env_file}',
        )
    )

    config_ok = False
    if runtime_paths.config_path.exists():
        try:
            config = load_dispatch_config_with_env(runtime_paths.config_path, runtime_paths.merged_env)
        except LocalSetupError as exc:
            checks.append(VerificationCheck(name='dispatch config', ok=False, detail=str(exc)))
        else:
            config_ok = True
            checks.append(
                VerificationCheck(
                    name='dispatch config',
                    ok=True,
                    detail=f'loaded {runtime_paths.config_path} with {len(config.project_channels)} project channel(s)',
                )
            )
            checks.append(
                VerificationCheck(
                    name='dispatch config project channels',
                    ok=bool(config.project_channels),
                    detail='project channels configured' if config.project_channels else 'no project channels configured',
                )
            )
    else:
        checks.append(
            VerificationCheck(
                name='dispatch config',
                ok=False,
                detail=f'missing: {runtime_paths.config_path}',
            )
        )

    plugin_yaml = plugin_dir / 'plugin.yaml'
    plugin_init = plugin_dir / '__init__.py'
    checks.append(
        VerificationCheck(
            name='plugin.yaml',
            ok=plugin_yaml.exists(),
            detail='found' if plugin_yaml.exists() else f'missing: {plugin_yaml}',
        )
    )
    checks.append(
        VerificationCheck(
            name='plugin __init__.py',
            ok=plugin_init.exists(),
            detail='found' if plugin_init.exists() else f'missing: {plugin_init}',
        )
    )

    env_flag = runtime_paths.merged_env.get('HERMES_ENABLE_PROJECT_PLUGINS')
    checks.append(
        VerificationCheck(
            name='HERMES_ENABLE_PROJECT_PLUGINS',
            ok=_bool_env(env_flag),
            detail=(
                f'enabled ({env_flag})' if _bool_env(env_flag) else 'disabled or unset; export HERMES_ENABLE_PROJECT_PLUGINS=true'
            ),
        )
    )

    ready = all(check.ok for check in checks) and config_ok
    return ProjectPluginVerificationReport(
        repo_root=runtime_paths.repo_root,
        env_file=runtime_paths.env_file,
        config_path=runtime_paths.config_path,
        plugin_dir=plugin_dir,
        ready=ready,
        checks=checks,
    )


def format_project_plugin_report(report: ProjectPluginVerificationReport) -> str:
    lines = [
        'Hermes project plugin verification',
        f'repo_root: {report.repo_root}',
        f'env_file: {report.env_file}',
        f'config_path: {report.config_path}',
        f'plugin_dir: {report.plugin_dir}',
        f'ready: {"yes" if report.ready else "no"}',
        '',
        'Checks',
    ]
    for check in report.checks:
        lines.append(f'  [{"ok" if check.ok else "fail"}] {check.name}: {check.detail}')
    return '\n'.join(lines)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Verify local Hermes project-plugin setup for this repository.')
    parser.add_argument('--repo-root', default='.', help='Repository root. Defaults to the current directory.')
    parser.add_argument('--env-file', help='Path to .env.local-style file. Defaults to <repo-root>/.env.local.')
    parser.add_argument('--config', dest='config_path', help='Path to dispatch config JSON. Defaults to config/dispatch.local.json or dispatch.test.json.')
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)
    report = verify_project_plugin(args.repo_root, env_file=args.env_file, config_path=args.config_path)
    print(format_project_plugin_report(report))
    return 0 if report.ready else 1


if __name__ == '__main__':
    raise SystemExit(main())
