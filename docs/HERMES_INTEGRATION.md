# Hermes Integration Guide

## Production shape

This project is designed to sit behind Hermes native Discord handling.

Keep Hermes native for:
- Discord bot and gateway lifecycle
- session persistence
- thread-native session identity
- native channel controls and delivery

Use this package for:
- dispatch-channel intake policy
- project-channel routing
- thread binding persistence
- `thread/channel -> project_dir` lookup
- optional worker orchestration decisions for Codex / Claude Code / Cowork

## Intended call flow

1. Hermes native Discord gateway receives a message.
2. Hermes builds a native message/session context.
3. Hermes calls into `HermesDiscordProjectExtension.decide_extension_action(...)`.
4. The extension returns one of:
   - `ignore`
   - `ask_user_for_clarification`
   - `create_thread`
   - `resume_thread`
5. Hermes keeps control of actual Discord operations.
6. After a thread is created or resumed, Hermes can persist/look up binding metadata through the extension.
7. Later tool calls may use the bound `project_dir` as a workdir hint.

## Core types

### HermesMessage
Framework-light message input from Hermes.

### HermesMessageContext
Carries:
- `channel_id`
- `thread_id`
- `parent_channel_id`

### HermesExtensionDecision
Structured return value for Hermes integration.

## Core services

### DispatchRouter
Resolves dispatch text into a project selection.

### BindingStore
Persists thread binding metadata as JSON.

### ThreadWorkflowService
Plans:
- create new thread binding
- resume existing thread binding
- project_dir inheritance from parent project channel

### HermesDiscordProjectExtension
Single facade Hermes should call.

## Config model

Use `examples/dispatch-config.json` as the initial format.

## Integration strategy

### Preferred approach
Patch or extend Hermes at the seam where Discord messages are already normalized into native session/message context.

### Avoid
- replacing Hermes with a separate Discord bot
- duplicating Hermes session persistence
- keeping a second in-memory conversation history as the source of truth

## Near-term next integration step

Wire the extension into a Hermes-side hook that:
- recognizes the configured dispatch channel
- calls `decide_extension_action(...)`
- creates/resumes threads using Hermes native Discord adapter behavior
- injects `project_dir` into downstream workdir selection
