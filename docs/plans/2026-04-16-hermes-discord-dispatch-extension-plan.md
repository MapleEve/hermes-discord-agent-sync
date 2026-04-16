# Hermes Discord Dispatch Extension Implementation Plan

> For Hermes: Use subagent-driven-development skill to implement this plan task-by-task.

Goal: build a Hermes-first Discord dispatch/project-thread routing layer that keeps Discord bot/session behavior native to Hermes while adding project routing, thread bindings, and project_dir inheritance.

Architecture: this project will be a Python package that can run as a Hermes-side extension or sidecar helper. Hermes remains the native Discord gateway. This package adds dispatch routing, project-channel bindings, thread binding persistence, and workspace lookup logic. Initial implementation targets a production-ready library + tests + docs, with Hermes integration seams prepared but not hard-coupled to one upstream patch.

Tech Stack: Python 3.11+, pytest, dataclasses, pathlib, JSON persistence.

---

### Task 1: Add Python project scaffolding
Objective: make the repo runnable and testable as a normal Python package.

Files:
- Create: `pyproject.toml`
- Create: `tests/conftest.py`
- Modify: `README.md`

Steps:
1. Add `pyproject.toml` with package metadata and pytest config.
2. Add minimal `tests/conftest.py`.
3. Update README with local dev/test instructions.
4. Verify with `python -m pytest -q` (expected: no failing tests).

### Task 2: Implement configuration loading
Objective: support loading dispatch and project-channel bindings from JSON/YAML-like file input.

Files:
- Modify: `src/config_models.py`
- Create: `src/config_loader.py`
- Create: `tests/test_config_loader.py`

Steps:
1. Add serialization/deserialization helpers for `DispatchConfig` and `ProjectChannelBinding`.
2. Support loading from JSON file path.
3. Validate required fields and normalize `project_dir` to `Path`.
4. Add tests for valid config, missing fields, and default handling.

### Task 3: Harden binding persistence
Objective: make thread binding persistence stable and test-covered.

Files:
- Modify: `src/binding_store.py`
- Create: `tests/test_binding_store.py`

Steps:
1. Add safe empty-state handling.
2. Add overwrite/update behavior.
3. Add corruption/error behavior for invalid JSON.
4. Add tests for read/write/update/get flows.

### Task 4: Implement dispatch routing logic
Objective: route dispatch messages to project channels deterministically.

Files:
- Modify: `src/dispatch_router.py`
- Create: `tests/test_dispatch_router.py`

Steps:
1. Support project-key and channel-name matching.
2. Support default project fallback.
3. Support ambiguous result reporting.
4. Add tests covering all decision branches.

### Task 5: Add thread workflow service layer
Objective: expose a service that creates/records the intended workflow state for new or resumed thread sessions.

Files:
- Create: `src/thread_service.py`
- Modify: `src/hermes_extension.py`
- Create: `tests/test_thread_service.py`

Steps:
1. Implement helpers for create-thread vs resume-thread decisions.
2. Add methods to create binding records from resolved project selection.
3. Add project_dir inheritance from parent project channel.
4. Add tests for new-thread and resume behaviors.

### Task 6: Add Hermes integration seam types
Objective: define a clean adapter seam so Hermes native Discord handling can call this package.

Files:
- Create: `src/integration_types.py`
- Modify: `src/hermes_extension.py`
- Create: `tests/test_hermes_extension.py`

Steps:
1. Define message/context input models for Hermes-side calls.
2. Return structured decisions for:
   - ignore
   - ask user for clarification
   - create thread
   - resume thread
3. Add tests for dispatch-channel decisions and thread binding lookups.

### Task 7: Add example config and operator docs
Objective: make the package understandable and operable.

Files:
- Create: `examples/dispatch-config.json`
- Create: `docs/HERMES_INTEGRATION.md`
- Modify: `docs/IMPLEMENTATION_NOTES.md`

Steps:
1. Add sample dispatch/project-channel config.
2. Document how Hermes native gateway would call into this package.
3. Document what remains Hermes-native versus bridge-only.

### Task 8: Run full verification and clean up
Objective: ensure everything passes and package is ready for next integration step.

Files:
- Modify as needed from prior tasks.

Steps:
1. Run `python -m pytest -q`.
2. Fix any failures.
3. Review package layout and imports.
4. Commit final implementation set.
