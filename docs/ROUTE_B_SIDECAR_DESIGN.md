# Route B Sidecar Design

## Confirmed model

- Project = Discord channel or forum
- Task/session = Discord thread
- Hermes native gateway remains the real bot/session owner
- This project provides metadata binding and orchestration support
- No Hermes core patching, no upstream PR dependency

## Why a sidecar exists

Hermes official plugin/hook surfaces are sufficient for:
- routing hints
- metadata persistence
- advisory context injection

They are not sufficient for guaranteed hard interception/rewrite of the native Discord message pipeline.

Therefore Route B uses a sidecar/controller for stronger automation while keeping Hermes native ownership of:
- bot connectivity
- session identity
- thread delivery

## Responsibilities split

### Hermes native
- Discord gateway and bot lifecycle
- native session persistence
- native thread/session ownership
- native message delivery

### Plugin layer (in this repo)
- dispatch inference
- project-channel resolution
- thread binding lookup/persistence
- project_dir/workspace metadata
- advisory routing context for Hermes

### Sidecar/controller
- project registry API
- resume/create-thread decision support
- worker orchestration policy
- optional agent/backend routing across Hermes/Codex/Claude Code/Cowork
- operator-facing state and introspection

## Data model

### Project
- project_key
- parent_channel_id
- channel_name
- category_id
- project_dir
- worker_policy (optional)

### Thread session binding
- thread_id
- parent_channel_id
- session_key (optional)
- project_key
- project_dir
- task_title
- created_at
- updated_at
- worker_target (optional)

### Dispatch request
- source_channel_id
- source_thread_id (optional)
- author_id
- raw_message
- inferred_project_key (optional)
- action_requested (create/resume/clarify/ignore)

## Sidecar API v1

### POST /dispatch/resolve
Input:
- channel_id
- author_id
- message

Output:
- action: ignore | clarify | create_thread | resume_thread
- project_key
- parent_channel_id
- task_title
- candidate_projects[]
- candidate_threads[]
- reason

### POST /bindings/thread
Create or update thread binding.

### GET /bindings/thread/{thread_id}
Lookup thread binding.

### GET /projects
List project channel bindings.

## Operator workflow

### Create new task
1. User posts in dispatch channel
2. Hermes plugin infers project or asks for clarification
3. Sidecar resolves create_thread decision
4. Hermes native thread creation happens in project channel
5. Plugin/sidecar stores binding
6. Subsequent thread messages inherit project_dir

### Resume task
1. User posts in dispatch channel or inside existing thread
2. Sidecar finds existing binding
3. Hermes resumes in thread context

## Integration strategy

### Short term
- sidecar is a local library module plus optional HTTP shim
- plugin calls into the library directly
- keep everything in one repo

### Medium term
- add HTTP server so external workers/admin tools can query the same registry
- support richer worker_target and agent routing

## Constraints
- no modification of official Hermes source
- no duplicate Discord bot implementation
- no duplicate session store replacing Hermes native behavior

## Immediate implementation plan
1. Add project registry module
2. Add sidecar decision service
3. Add optional HTTP facade
4. Add tests for create/resume decisions and registry queries
5. Keep plugin wrapper calling the same core decision engine
