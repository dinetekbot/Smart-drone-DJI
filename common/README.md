# common — Shared code

Modules reused across several steps: Tello connection, video thread, telemetry
thread, HUD rendering, and later the PID controller.

Filled by extraction over time: as soon as a piece of `fly.py` is needed by a
second step, we factor it out here.
