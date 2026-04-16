# Implementation Notes

Current direction:
- Keep Discord bot/session/thread behavior inside Hermes native gateway
- Add a small extension layer for dispatch routing and thread/project bindings
- Keep references local-only and untracked

Near-term build order:
1. Config loader for dispatch + project channel bindings
2. Binding store for thread -> project/session metadata
3. Dispatch routing logic
4. Hermes integration seam (native gateway hook or sidecar helper)
5. Tests for project resolution and binding persistence
