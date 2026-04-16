# Implementation Notes

Current direction:
- Keep Discord bot/session/thread behavior inside Hermes native gateway
- Add a small extension layer for dispatch routing and thread/project bindings
- Keep references local-only and untracked

Implemented so far:
- package scaffolding with pytest
- dispatch/project config models and JSON loader
- binding persistence with tests
- routing logic with ambiguity handling
- thread workflow service for create/resume decisions
- Hermes integration seam types and extension facade
- Route B sidecar registry and decision service
- project channel modeled as a scoped workbench (direct chat + new/resume/fork child sessions)
- workdir hint resolution from project scope and thread bindings

Near-term build order:
1. Wire this package into Hermes native Discord handling
2. Add project_dir -> workdir injection strategy
3. Add operator-friendly clarification/resume UX
4. Add optional worker orchestration policies for Codex / Claude Code / Cowork
