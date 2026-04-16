# Config Model

## Rule of thumb

- Secrets and local runtime knobs go in `.env.local`
- Project/channel/workspace bindings go in JSON config

## `.env.local`
Use env for:
- `DISCORD_BOT_TOKEN`
- local state directory
- feature toggles
- Hermes plugin enablement

Do **not** model one project per env var.

## `config/dispatch.local.json`
Use JSON for:
- dispatch channel id
- default project policy
- the full list of project channel bindings

Example shape:

```json
{
  "dispatch_channel_id": "123456789012345678",
  "prompt_on_ambiguous_project": true,
  "default_project_key": null,
  "project_channels": [
    {
      "channel_id": "234567890123456789",
      "project_key": "alpha",
      "project_dir": "/srv/workspaces/alpha",
      "channel_name": "proj-alpha",
      "category_id": "345678901234567890"
    }
  ]
}
```

## What `default_project_key` means

`default_project_key` is an optional fallback used only when a message does not clearly identify a project.

Behavior:
- If a dispatch message clearly matches a project, Hermes uses the matched project.
- If a dispatch message is ambiguous, Hermes should ask for clarification.
- If a dispatch message has no project signal at all and `default_project_key` is set, Hermes may route to that default project.
- If `default_project_key` is `null`, no silent fallback happens.

Recommended default for safety:

```json
"default_project_key": null
```

Use a non-null default only if you truly have one primary project.

## Scaling to many projects

For many projects, keep them as entries in `project_channels`.

That means you should have:
- one JSON file
- many project objects
- no `PROJECT_ALPHA_CHANNEL_ID`, `PROJECT_BETA_CHANNEL_ID`, etc. env explosion

If later we add operator commands or admin UI, those commands should update this registry/config — not spawn more env vars.
