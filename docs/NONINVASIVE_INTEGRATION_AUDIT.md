# Non-invasive Hermes Integration Audit

## Constraint

This project must not require:
- modifying official Hermes source
- maintaining a fork of Hermes
- opening an upstream PR as a prerequisite for production use

Therefore integration must use only supported surfaces:
- Hermes plugins
- plugin hooks
- gateway hooks
- project-local plugin loading

## Confirmed supported surfaces

### Plugins
Official Hermes plugin support allows:
- project-local plugins under `./.hermes/plugins/` (requires `HERMES_ENABLE_PROJECT_PLUGINS=true`)
- `register(ctx)` hook registration
- tool registration
- CLI command registration

### Plugin hooks
Official plugin hooks include:
- `pre_llm_call`
- `post_llm_call`
- `on_session_start`
- `on_session_end`
- tool hooks

### Gateway hooks
Gateway hooks can observe session and agent lifecycle events, but are better suited for logging/automation than message-routing control.

## What can be done non-invasively

### 1. Project-local plugin packaging
This project can be wrapped as a Hermes project plugin and loaded without modifying Hermes source.

### 2. Dispatch hints via `pre_llm_call`
The plugin can inspect available context and inject routing hints into the current user turn.
This supports:
- identifying likely project matches
- asking the model to clarify ambiguous routing
- surfacing known thread binding metadata
- surfacing project_dir metadata for downstream tool use

### 3. Binding persistence outside Hermes core
The package can maintain thread binding state in its own state directory without changing Hermes session storage.

### 4. Operator-visible local config
The package can rely on project-local config and env files without changing Hermes config schema.

## What cannot be guaranteed non-invasively

### 1. Deterministic interception before Hermes native Discord routing
Without modifying Hermes gateway/Discord source, the plugin cannot fully replace or deterministically short-circuit the native Discord message path.

### 2. Native automatic thread creation from plugin hooks alone
A plugin hook can inject instructions or hints, but cannot directly command the native Discord adapter to create or reroute threads unless Hermes itself exposes such a callable seam.

### 3. Hard session-key rewriting
Session keys are built inside Hermes gateway/session code. We can align with native thread semantics, but not redefine core session-key construction without changing Hermes source.

## Practical production strategy

Use a hybrid but non-invasive approach:

1. Hermes remains the real Discord bot and session owner.
2. This project runs as a project plugin.
3. The plugin injects routing/workspace hints through supported hook surfaces.
4. Operators use dispatch/project-thread workflow conventions aligned with Hermes native thread behavior.
5. If stricter automation is needed later, it should be implemented as a sidecar/operator workflow rather than a Hermes source patch.

## Current recommendation

Treat the plugin as:
- authoritative for project/channel/thread binding metadata
- advisory for dispatch routing decisions
- advisory for project_dir/workdir hints

Treat Hermes native Discord behavior as:
- authoritative for bot entrypoint
- authoritative for thread/session ownership
- authoritative for response delivery
