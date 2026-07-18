# Step 01 — Manual control

Fly the Tello from the keyboard, with the live video stream and a telemetry
overlay (battery, height, FPS). This is the foundation: every later step reuses
this control loop.

![demo](../assets/01-manual-control.gif)

## What you learn

- The difference between **flying by distance** and **flying by velocity**, and
  why only the latter enables automation.
- Structuring a real-time program into **threads** so the control loop never
  blocks.
- The **heartbeat**: why a drone needs to be talked to continuously.
- Cleanly modelling the state of a physical system (ground / taking off / flying).

## Prerequisites

```bash
pip install djitellopy opencv-python pygame
```

A DJI Tello (or Tello Talent), charged, and a connection to its Wi-Fi network.

## How to run

```bash
python3 fly.py
```

| Key | Action |
|-----|--------|
| Arrows | Forward / back / left / right |
| W / S | Up / down |
| A / D | Rotate left / right |
| T | Take off |
| L | Land |
| ESC | Land and quit |

Recommended first run: launch **without taking off**, check that the video shows
up and the HUD reports ~20 FPS. Then press `T` to take off.

## How it works

### Velocity, not distance

The naive API, `tello.move_forward(30)`, **blocks** the program for the whole
duration of the move — the video freezes. Instead we use:

```python
tello.send_rc_control(left_right, forward_back, up_down, yaw)
```

Each value is a **velocity** from -100 to 100. We resend it 20 times per second.
Nothing blocks, and crucially: this is the interface an automatic controller
(step 03) will be able to drive.

### Three threads

| Thread | Role | Why separate |
|--------|------|--------------|
| Main | Keyboard, control, display | Must run at 20 Hz without stutter |
| Video (djitellopy) | Decodes the H.264 stream | Provided by the library, never blocks |
| Telemetry | Reads battery / height at 1 Hz | Each request blocks ~50 ms |

### Flight state machine

Takeoff is not instantaneous: the drone replies `ok` as soon as it **accepts**
the command, not when it has finished climbing. So we model four states —
`GROUND → TAKING OFF → FLYING → LANDING` — and only send velocity commands
**while flying**. During takeoff and landing the drone flies itself, and any
`rc` command would break its automatic sequence.

## Pitfalls encountered (and how we solved them)

> This section documents the real bugs met during development. That is often
> where the time is lost — might as well share it.

**1. The drone takes off then cuts out immediately.**
An `rc 0 0 0 0` command sent during the climb was overriding the automatic
takeoff sequence. → Send nothing until the state is `FLYING` (a ~3 s settling
delay after `takeoff`).

**2. The drone lands by itself after ~15 seconds.**
This is the Tello **failsafe**: with no command received for ~15 s, it lands for
safety. *Reads* (`get_battery`) do not count, only *commands* (`send_rc_control`)
reset the counter. → The control loop sends a command every iteration, even when
idle (`rc 0 0 0 0`).

**3. The drone refuses to take off / lands spontaneously.**
Three possible causes, diagnosed with [`diag_hover.py`](diag_hover.py):
- **Battery too low** — the Tello refuses takeoff below a threshold.
- **Overheating** — after several back-to-back flights it lands by force. Let it
  cool down with the battery removed.
- **Visual positioning** — over a plain, shiny or dark floor, the downward camera
  finds no reference. Fly over a textured, contrasted surface.

**4. Console flooded with logs.**
djitellopy logs every `rc` command at `INFO` level, i.e. 20 lines/second.
→ `Tello.LOGGER.setLevel(logging.WARNING)`.

## Files

| File | Role |
|------|------|
| [`fly.py`](fly.py) | The full manual control program |
| [`diag_takeoff.py`](diag_takeoff.py) | Isolated takeoff diagnostic (sensors, attitude) |
| [`diag_hover.py`](diag_hover.py) | Spontaneous-landing diagnostic (temp/battery/height) |

## Next step

→ [02 — Object detection](../02-object-detection/): we plug YOLO into this video
stream, in a dedicated inference thread.
