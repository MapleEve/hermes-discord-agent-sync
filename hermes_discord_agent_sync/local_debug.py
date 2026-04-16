from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from .config_models import DispatchConfig
from .env_tools import load_dotenv_file, merge_env, resolve_state_dir
from .hermes_extension import HermesDiscordProjectExtension
from .integration_types import HermesMessage, HermesMessageContext
from .sidecar_models import DispatchRequest
from .workflow_runner import LocalWorkflowPlan, build_local_workflow_runner


@dataclass(slots=True)
class LocalRuntimePaths:
    repo_root: Path
    env_file: Path
    config_path: Path
    state_dir: Path
    merged_env: dict[str, str]


@dataclass(slots=True)
class LocalDebugRun:
    paths: LocalRuntimePaths
    message: HermesMessage
    context: HermesMessageContext
    request: DispatchRequest
    extension_decision_action: str
    extension_decision_reason: str
    workflow_plan: LocalWorkflowPlan
    advisory_context: str | None


class LocalSetupError(ValueError):
    pass


_DEF_PLUGIN_CONTEXT_PREFIX = '[discord-dispatch-extension]'


def resolve_local_runtime_paths(
    repo_root: str | Path = '.',
    *,
    env_file: str | Path | None = None,
    config_path: str | Path | None = None,
    state_dir: str | Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> LocalRuntimePaths:
    root = Path(repo_root).resolve()
    resolved_env_file = Path(env_file) if env_file is not None else root / '.env.local'
    env_values = load_dotenv_file(resolved_env_file)
    merged_env = merge_env(env_values, dict(environ or os.environ))

    resolved_config_path: Path
    if config_path is not None:
        resolved_config_path = Path(config_path)
    else:
        local_config = root / 'config' / 'dispatch.local.json'
        test_config = root / 'config' / 'dispatch.test.json'
        resolved_config_path = local_config if local_config.exists() else test_config

    resolved_state_dir = Path(state_dir) if state_dir is not None else resolve_state_dir(merged_env)
    if not resolved_state_dir.is_absolute():
        resolved_state_dir = root / resolved_state_dir

    return LocalRuntimePaths(
        repo_root=root,
        env_file=resolved_env_file,
        config_path=resolved_config_path,
        state_dir=resolved_state_dir,
        merged_env=merged_env,
    )


def render_config_template(raw_text: str, env: Mapping[str, str]) -> str:
    rendered = raw_text
    for key, value in env.items():
        rendered = rendered.replace('${' + str(key) + '}', str(value))
    return rendered


def load_dispatch_config_with_env(path: str | Path, env: Mapping[str, str]) -> DispatchConfig:
    config_path = Path(path)
    if not config_path.exists():
        raise LocalSetupError(f'dispatch config not found: {config_path}')
    raw = config_path.read_text(encoding='utf-8')
    rendered = render_config_template(raw, env)
    try:
        payload = json.loads(rendered)
    except json.JSONDecodeError as exc:
        raise LocalSetupError(f'invalid dispatch config JSON: {config_path}') from exc
    try:
        return DispatchConfig.from_dict(payload)
    except ValueError as exc:
        raise LocalSetupError(f'invalid dispatch config values: {exc}') from exc


def load_local_extension(
    repo_root: str | Path = '.',
    *,
    env_file: str | Path | None = None,
    config_path: str | Path | None = None,
    state_dir: str | Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> tuple[HermesDiscordProjectExtension, LocalRuntimePaths]:
    paths = resolve_local_runtime_paths(
        repo_root,
        env_file=env_file,
        config_path=config_path,
        state_dir=state_dir,
        environ=environ,
    )
    config = load_dispatch_config_with_env(paths.config_path, paths.merged_env)
    extension = HermesDiscordProjectExtension(config=config, state_dir=paths.state_dir)
    return extension, paths


def render_plan_context(plan: LocalWorkflowPlan) -> str | None:
    if plan.should_ignore:
        return None
    if plan.should_ask_for_clarification:
        names = ', '.join(plan.candidate_projects)
        return (
            f'{_DEF_PLUGIN_CONTEXT_PREFIX} Routing is ambiguous. '
            f'Ask the user which project to use. Candidates: {names}.'
        )
    if plan.should_handle_in_project_channel:
        return (
            f'{_DEF_PLUGIN_CONTEXT_PREFIX} Project-scoped channel chat. '
            f'project_key={plan.project_key}, channel={plan.target_channel_id}, workdir_hint={plan.workdir_hint}. '
            f'Stay within this bound project scope.'
        )
    if plan.should_create_thread_in_project_channel:
        return (
            f'{_DEF_PLUGIN_CONTEXT_PREFIX} Create or continue work in a project thread. '
            f'project_key={plan.project_key}, parent_channel={plan.target_channel_id}, '
            f'task_title={plan.task_title}, workdir_hint={plan.workdir_hint}. '
            f'Use Hermes native Discord thread behavior if available; otherwise ask the user to continue in the appropriate project thread.'
        )
    if plan.should_resume_existing_thread:
        return (
            f'{_DEF_PLUGIN_CONTEXT_PREFIX} Resume existing thread. '
            f'project_key={plan.project_key}, parent_channel={plan.target_channel_id}, thread_id={plan.target_thread_id}, '
            f'task_title={plan.task_title}, workdir_hint={plan.workdir_hint}.'
        )
    if plan.should_fork_existing_thread:
        return (
            f'{_DEF_PLUGIN_CONTEXT_PREFIX} Fork existing thread into a new child session. '
            f'project_key={plan.project_key}, parent_channel={plan.target_channel_id}, source_thread_id={plan.source_thread_id}, '
            f'task_title={plan.task_title}, workdir_hint={plan.workdir_hint}.'
        )
    return None


def run_local_debug(
    extension: HermesDiscordProjectExtension,
    *,
    paths: LocalRuntimePaths,
    channel_id: str,
    message: str,
    author_id: str = 'debug-user',
    thread_id: str | None = None,
    parent_channel_id: str | None = None,
    message_id: str = 'debug-message',
) -> LocalDebugRun:
    context = HermesMessageContext(
        channel_id=str(channel_id),
        thread_id=str(thread_id) if thread_id else None,
        parent_channel_id=str(parent_channel_id) if parent_channel_id else None,
    )
    hermes_message = HermesMessage(message_id=message_id, content=message, author_id=str(author_id))
    decision = extension.decide_extension_action(hermes_message, context)
    request = DispatchRequest(
        channel_id=str(channel_id),
        author_id=str(author_id),
        message=message,
        thread_id=str(thread_id) if thread_id else None,
    )
    runner = build_local_workflow_runner(extension)
    plan = runner.plan(request)
    advisory_context = render_plan_context(plan)
    return LocalDebugRun(
        paths=paths,
        message=hermes_message,
        context=context,
        request=request,
        extension_decision_action=decision.action,
        extension_decision_reason=decision.reason,
        workflow_plan=plan,
        advisory_context=advisory_context,
    )


def format_debug_run(run: LocalDebugRun) -> str:
    lines = [
        'Hermes Discord local debug run',
        f'repo_root: {run.paths.repo_root}',
        f'env_file: {run.paths.env_file} ({"present" if run.paths.env_file.exists() else "missing"})',
        f'config_path: {run.paths.config_path}',
        f'state_dir: {run.paths.state_dir}',
        '',
        'Input',
        f'  channel_id: {run.request.channel_id}',
        f'  thread_id: {run.request.thread_id or "-"}',
        f'  parent_channel_id: {run.context.parent_channel_id or "-"}',
        f'  author_id: {run.request.author_id}',
        f'  message: {run.request.message}',
        '',
        'Extension decision',
        f'  action: {run.extension_decision_action}',
        f'  reason: {run.extension_decision_reason}',
        '',
        'Workflow plan',
        f'  action: {run.workflow_plan.action}',
        f'  reason: {run.workflow_plan.reason}',
        f'  project_key: {run.workflow_plan.project_key or "-"}',
        f'  target_channel_id: {run.workflow_plan.target_channel_id or "-"}',
        f'  target_thread_id: {run.workflow_plan.target_thread_id or "-"}',
        f'  source_thread_id: {run.workflow_plan.source_thread_id or "-"}',
        f'  task_title: {run.workflow_plan.task_title or "-"}',
        f'  workdir_hint: {run.workflow_plan.workdir_hint or "-"}',
        f'  candidate_projects: {", ".join(run.workflow_plan.candidate_projects) or "-"}',
        f'  candidate_threads: {", ".join(run.workflow_plan.candidate_threads) or "-"}',
        '',
        'Plugin advisory context',
        f'  {run.advisory_context or "<none>"}',
    ]
    return '\n'.join(lines)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Run a local Hermes Discord debug dispatch evaluation.')
    parser.add_argument('--repo-root', default='.', help='Repository root. Defaults to the current directory.')
    parser.add_argument('--env-file', help='Path to .env.local-style file. Defaults to <repo-root>/.env.local.')
    parser.add_argument('--config', dest='config_path', help='Path to dispatch config JSON. Defaults to config/dispatch.local.json or dispatch.test.json.')
    parser.add_argument('--state-dir', help='State directory for thread bindings. Defaults to HDS_STATE_DIR or .local/state.')
    parser.add_argument('--channel-id', required=True, help='Current Discord channel id.')
    parser.add_argument('--thread-id', help='Current Discord thread id, if any.')
    parser.add_argument('--parent-channel-id', help='Parent project channel id for thread simulation.')
    parser.add_argument('--author-id', default='debug-user', help='Synthetic author id. Defaults to debug-user.')
    parser.add_argument('--message-id', default='debug-message', help='Synthetic message id. Defaults to debug-message.')
    parser.add_argument('--message', required=True, help='Message content to simulate.')
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)
    try:
        extension, paths = load_local_extension(
            args.repo_root,
            env_file=args.env_file,
            config_path=args.config_path,
            state_dir=args.state_dir,
        )
        run = run_local_debug(
            extension,
            paths=paths,
            channel_id=args.channel_id,
            message=args.message,
            author_id=args.author_id,
            thread_id=args.thread_id,
            parent_channel_id=args.parent_channel_id,
            message_id=args.message_id,
        )
    except LocalSetupError as exc:
        parser.exit(status=2, message=f'local debug setup error: {exc}\n')
    print(format_debug_run(run))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
