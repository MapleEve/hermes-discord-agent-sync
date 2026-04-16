# Local Integration Testing

This project is a Hermes-first extension layer. For local integration review, keep Hermes as the real Discord bot/gateway and use this package only for routing/binding logic.

## Files

- `.env.example` — local secret/config template
- `config/dispatch.test.json` — local routing template
- `docs/HERMES_INTEGRATION.md` — production integration intent
- `docs/CONFIG_MODEL.md` — what belongs in env vs structured project config

## Recommended local setup

### 1. Copy local environment file

```bash
cp .env.example .env.local
```

Fill in:
- `DISCORD_BOT_TOKEN`
- `DISPATCH_CHANNEL_ID`
- `PROJECT_ALPHA_CHANNEL_ID`
- `PROJECT_BETA_CHANNEL_ID`
- `PROJECT_CATEGORY_ID`

Do not commit `.env.local`.

### 2. Prepare routing config

Copy and materialize the test config:

```bash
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

### 3. Validate local config loading

```bash
python - <<'PY'
from hermes_discord_agent_sync.config_loader import load_dispatch_config
cfg = load_dispatch_config('config/dispatch.local.json')
print(cfg)
PY
```

### 4. Validate package tests

```bash
python -m pytest -q
```

### 5. Hermes-side manual integration target

At the Hermes seam, the native Discord handler should call:
- `HermesDiscordProjectExtension.decide_extension_action(...)`
- `HermesDiscordProjectExtension.plan_thread_workflow(...)`
- `HermesDiscordProjectExtension.get_project_dir_for_thread(...)`
- `LocalWorkflowRunner.plan(...)` when a local caller wants an explicit executable work plan from `DispatchRequest`
- `plan_from_extension_decision(...)` when a local caller wants to normalize Hermes extension advice into the same work-plan shape

## Notes

- Keep Discord operations native to Hermes.
- Keep thread/session ownership native to Hermes.
- Use this package only to decide and persist routing/binding metadata.
- For local review, `.env.local` is expected. In production, prefer the operator’s normal Hermes secret/config flow.
