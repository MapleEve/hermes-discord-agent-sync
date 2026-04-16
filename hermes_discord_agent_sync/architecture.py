"""Project architecture constants and shared design notes.

Initial bootstrap only. Implementation will be added incrementally.
"""

DISPATCH_MODEL = "dispatch-channel -> project-channel -> thread-session"

HERMES_NATIVE_RESPONSIBILITIES = [
    "discord gateway",
    "session persistence",
    "thread-native session identity",
    "channel controls",
]

BRIDGE_RESPONSIBILITIES = [
    "dispatch policy",
    "project routing",
    "resume/create-thread workflow",
    "project_dir binding",
    "worker orchestration",
]
