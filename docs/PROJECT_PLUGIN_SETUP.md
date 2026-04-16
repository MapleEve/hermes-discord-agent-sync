# Project Plugin Setup

## Goal

Load this project as a Hermes project-local plugin without modifying Hermes source.

## Files

Project-local plugin wrapper:
- `.hermes/plugins/discord-dispatch-extension/plugin.yaml`
- `.hermes/plugins/discord-dispatch-extension/__init__.py`

## Enable project plugins

Hermes disables project-local plugins by default. Enable them explicitly:

```bash
export HERMES_ENABLE_PROJECT_PLUGINS=true
```

## Local setup

```bash
cp .env.example .env.local
python - <<'PY'
from pathlib import Path
from hermes_discord_agent_sync.env_tools import load_dotenv_file

env = load_dotenv_file('.env.local')
raw = Path('config/dispatch.test.json').read_text(encoding='utf-8')
for key, value in env.items():
    raw = raw.replace('${' + key + '}', value)
Path('config/dispatch.local.json').write_text(raw, encoding='utf-8')
print('wrote config/dispatch.local.json')
PY
```

## Run Hermes from this project

From the repo root:

```bash
export HERMES_ENABLE_PROJECT_PLUGINS=true
hermes
```

## Current behavior

The project plugin uses `pre_llm_call` to run the local workflow runner and inject routing/workspace context.
It does not replace Hermes native Discord handling.

Current workdir strategy:
- dispatch -> resolved project channel provides a `workdir_hint`
- project channel scoped chat uses the bound project scope
- thread resume uses the bound thread/project `workdir_hint`
- the plugin renders these decisions into advisory context for Hermes-native execution

## Production note

This is the non-invasive path. It is suitable when you want Hermes-native Discord ownership and do not want to maintain a Hermes fork.
