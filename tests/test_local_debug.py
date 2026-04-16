from __future__ import annotations

from pathlib import Path

from hermes_discord_agent_sync.binding_store import ThreadBindingRecord
from hermes_discord_agent_sync.local_debug import format_debug_run, load_local_extension, run_local_debug


def _write_local_repo_files(repo_root: Path) -> None:
    (repo_root / 'config').mkdir(parents=True, exist_ok=True)
    (repo_root / '.env.local').write_text(
        'DISPATCH_CHANNEL_ID=dispatch\nPROJECT_ALPHA_CHANNEL_ID=11\nHDS_STATE_DIR=.local/state\n',
        encoding='utf-8',
    )
    (repo_root / 'config' / 'dispatch.local.json').write_text(
        '{\n'
        '  "dispatch_channel_id": "${DISPATCH_CHANNEL_ID}",\n'
        '  "default_project_key": "alpha",\n'
        '  "project_channels": [\n'
        '    {\n'
        '      "channel_id": "${PROJECT_ALPHA_CHANNEL_ID}",\n'
        '      "project_key": "alpha",\n'
        '      "project_dir": "/tmp/alpha-worktree",\n'
        '      "channel_name": "proj-alpha"\n'
        '    }\n'
        '  ]\n'
        '}\n',
        encoding='utf-8',
    )


def test_local_debug_runner_formats_dispatch_decision(tmp_path: Path) -> None:
    _write_local_repo_files(tmp_path)
    extension, paths = load_local_extension(tmp_path, environ={})

    run = run_local_debug(
        extension,
        paths=paths,
        channel_id='dispatch',
        author_id='u1',
        message='please route this to proj-alpha',
    )
    output = format_debug_run(run)

    assert run.extension_decision_action == 'create_thread'
    assert run.workflow_plan.action == 'create_thread_in_project_channel'
    assert run.workflow_plan.project_key == 'alpha'
    assert '[discord-dispatch-extension] Create or continue work in a project thread.' in output
    assert 'Workflow plan' in output
    assert 'project_key: alpha' in output


def test_local_debug_runner_uses_thread_binding_context(tmp_path: Path) -> None:
    _write_local_repo_files(tmp_path)
    extension, paths = load_local_extension(tmp_path, environ={})
    extension.bindings.put(
        ThreadBindingRecord(
            thread_id='thread-42',
            parent_channel_id='11',
            project_key='alpha',
            project_dir='/tmp/alpha-worktree',
            task_title='Investigate bug',
        )
    )

    run = run_local_debug(
        extension,
        paths=paths,
        channel_id='thread-42',
        parent_channel_id='11',
        thread_id='thread-42',
        author_id='u1',
        message='continue the investigation',
    )

    assert run.extension_decision_action == 'resume_thread'
    assert run.workflow_plan.action == 'resume_existing_thread'
    assert run.workflow_plan.target_thread_id == 'thread-42'
    assert run.advisory_context is not None
    assert 'Resume existing thread.' in run.advisory_context
