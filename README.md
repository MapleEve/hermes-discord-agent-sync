# hermes-discord-agent-sync

Sync/orchestration workspace for Hermes, Discord, Codex, and Claude Code.

Planned scope:
- Hermes-native Discord bot as the primary entrypoint
- Bridge/orchestrator only for gaps Hermes does not handle natively
- Claude Code dispatch via channel/thread workflow
- Codex integration as a worker/sync layer where needed
- Project/session routing design for Discord channel -> thread -> workspace flow

## Local development

Requirements:
- Python 3.11+

Create a virtual environment and install the project in editable mode:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .[dev]
```

## Running tests

Run the test suite from the repository root:

```bash
python -m pytest -q
```

## Local integration review

For local Hermes/Discord review:

```bash
cp .env.example .env.local
python -m pytest -q
```

Then follow:
- `docs/LOCAL_INTEGRATION.md` for local materialization and runner usage
- `docs/CONFIG_MODEL.md` for the config split between env and project/channel bindings

The repository ships as the `hermes_discord_agent_sync` Python package for local development and testing.

For local orchestration, `LocalWorkflowRunner` converts sidecar dispatch decisions into executable caller work plans such as `handle_in_project_channel`, `create_thread_in_project_channel`, `resume_existing_thread`, and `fork_existing_thread`, including `workdir_hint` where project scope is known.

## Local debug runner

Simulate a Discord message and print the Hermes extension decision, local workflow plan, and plugin advisory context:

```bash
python scripts/run_local_debug.py \
  --repo-root . \
  --channel-id dispatch \
  --message "please handle this in proj-alpha"
```

By default the runner reads `.env.local`, then prefers `config/dispatch.local.json` and falls back to `config/dispatch.test.json`.
Use `--thread-id` and `--parent-channel-id` to simulate thread traffic.

## Project plugin verification

Check whether the local project-plugin setup is ready:

```bash
python scripts/verify_project_plugin.py --repo-root .
```

This verifies `.env.local`, the resolved dispatch config, the project plugin wrapper files, and `HERMES_ENABLE_PROJECT_PLUGINS`.
