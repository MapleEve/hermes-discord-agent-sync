# Hermes Discord Native Audit

## Goal

Determine what should stay Hermes-native versus what should be implemented as a bridge/orchestrator layer for this project.

## Audit baseline

Local references copied into this repo:

- `references/hermes-current/discord.py`
- `references/hermes-current/session.py`
- `references/hermes-current/base.py`
- `references/hermes-current/run.py`
- `references/kitchengun/discord_hermes_bot.py`
- `references/kitchengun/discord_task_flow.py`
- `references/kitchengun/orchestrator.py`
- `references/kitchengun/agent_pool.py`
- `references/kitchengun/hermes_bridge.py`

## Hermes-native capabilities confirmed

### 1. Discord message/session ingestion
Hermes already has a native Discord gateway adapter and session model.

Relevant files:
- `references/hermes-current/discord.py`
- `references/hermes-current/session.py`

What it gives us:
- native Discord bot handling
- gateway lifecycle and routing
- native session persistence
- native source model with `chat_id`, `thread_id`, `user_id`

### 2. Thread-native session model
Hermes native session keys include `thread_id`.

This means the intended native model is:
- parent channel = routing/workspace container
- thread = actual working session

This is strongly aligned with our desired workflow.

### 3. Auto-thread support
Hermes already has:
- `_auto_create_thread`
- `_create_thread`
- `DISCORD_AUTO_THREAD`
- `DISCORD_NO_THREAD_CHANNELS`

So creating a new thread per task is a native pattern, not a custom hack.

### 4. Channel/forum-aware routing primitives
Hermes already has:
- allowed/ignored/free-response channel controls
- forum parent detection
- `channel_skill_bindings`

This is enough to support:
- dispatch channel restrictions
- project-channel-specific behaviors
- forum/thread inheritance patterns

## Hermes-native gaps confirmed

### 1. No native project directory binding
Hermes does not natively provide:
- `channel_id -> project_dir`
- `thread_id -> project_dir`
- automatic `workdir` injection based on Discord routing

This is a real gap and must be filled by this project.

### 2. No native dispatch workflow UX
Hermes does not ship a full productized flow for:
- dispatch channel intake
- choose project channel
- choose new thread vs resume thread
- bind thread to workspace metadata

It has the primitives, but not the business workflow.

### 3. No native cross-agent orchestration policy
Hermes has delegation and child agents, but not the exact policy layer we want for:
- Hermes
- Codex
- Claude Code
- Claude Cowork

That policy/router belongs in the bridge/orchestrator layer.

## KitchenGun reference audit

## What is useful

### 1. Orchestrator shape
`references/kitchengun/orchestrator.py` contains a useful pattern for:
- task decomposition
- agent registry lookup
- worker pool execution
- structured orchestration response

### 2. Agent pool / registry concepts
Useful concepts to adapt:
- `agent_pool.py`
- `agent_registry.py` pattern implied by orchestrator
- `skill_registry.py` pattern implied by orchestrator

### 3. Structured bridge response shape
The bridge approach is useful for a sidecar/orchestrator API that returns normalized actions.

## What should NOT replace Hermes-native behavior

### 1. Discord bot entrypoint
`references/kitchengun/discord_hermes_bot.py` is not Hermes-native gateway usage.
It creates a standalone Discord client and its own conversation cache.

For this project, that should NOT become the primary bot path.

### 2. Conversation memory/cache
The KitchenGun bot keeps simple in-memory history keyed by `(channel_id, user_id)`.
That is weaker than Hermes-native sessioning and should not replace it.

## Architecture rule for this project

### Keep native in Hermes
Use Hermes-native behavior for:
- Discord bot/gateway
- session persistence
- thread session identity
- native channel controls
- native tools/memory/cron delivery

### Add only the missing layer
Use our custom layer only for:
- dispatch channel intake policy
- project-channel routing
- resume vs create-thread workflow
- channel/thread -> project_dir binding
- worker selection across Hermes / Codex / Claude Code / Claude Cowork

## Implementation consequence

The target design is:

`Discord (Hermes native) -> Dispatch policy -> Project channel -> Thread session (Hermes native) -> project_dir binding -> optional orchestrator sidecar`

Not:

`Discord custom bot -> custom session store -> bridge -> Hermes`

## Recommendation

Build this project as a Hermes-first extension layer.

- Do not replace Hermes native Discord bot handling.
- Do not replace Hermes native sessioning.
- Do implement project routing and workspace binding.
- Do optionally expose a sidecar orchestration API for non-Hermes workers.
