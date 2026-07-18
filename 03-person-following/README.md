# Step 03 — Person following 🎯

**Goal:** the drone keeps a person centred in the image and at a constant
distance, autonomously.

**Key idea:** the gap between the bounding box centre and the image centre is an
**error** → a **PID** controller turns it into a `send_rc_control` command. This
is the heart of visual servoing.

**Skills:** control theory, PID tuning, feedback loop.

_Planned._
