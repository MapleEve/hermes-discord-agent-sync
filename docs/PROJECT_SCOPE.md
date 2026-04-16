# Project Scope

This repository is for building a Discord-centered orchestration layer around Hermes.

Design principles:
- Prefer Hermes native Discord/gateway capabilities whenever possible
- Use a bridge/orchestrator only for gaps Hermes does not natively cover
- Model work as dispatch channel -> project channel -> thread session
- Keep Codex and Claude Code as worker/execution layers, not the primary Discord bot

Current stack targets:
- Hermes
- Discord
- Codex
- Claude Code

Open questions:
- Exact routing rules from dispatch channel to project channel
- Resume existing thread vs create new thread UX
- thread/channel -> project_dir binding mechanism
- Which tasks stay Hermes-native vs go through bridge/orchestrator
