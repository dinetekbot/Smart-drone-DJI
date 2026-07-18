# Smart Drone DJI — Vision & Autonomy on a Tello Talent

> Turning a DJI Tello Talent into a smart drone, step by step: from manual
> control all the way to SLAM, through object detection, person following and
> face recognition.

Each step is a **self-contained mini-project**, with its own folder, code and a
README explaining the goal, how it works, and the pitfalls encountered.
Everything runs on **CPU only** — no GPU required.

![Manual control demo](assets/01-manual-control.gif)

*Live video, keyboard control and a telemetry HUD (battery, height, FPS).
Full-quality clip: [`assets/Demo_tello_control.mp4`](assets/Demo_tello_control.mp4).*

---

## Roadmap

| # | Step | Skills | Status |
|---|------|--------|--------|
| 01 | [Manual control](01-manual-control/) | Real-time control loop, threading, video stream | ✅ Done |
| 02 | [Object detection](02-object-detection/) | YOLOv8, real-time inference, CPU threading | 🚧 In progress |
| 03 | [Person following](03-person-following/) | Visual servoing, PID controller | ⬜ Planned |
| 04 | [Face recognition](04-face-recognition/) | Face encodings, identification | ⬜ Planned |
| 05 | [Marker navigation](05-marker-navigation/) | ArUco, localization, waypoints | ⬜ Planned |
| 06 | [SLAM](06-slam/) | Simultaneous localization and mapping | ⬜ Planned |

---

## Hardware

- **DJI Tello Talent (RoboMaster TT)** — Wi-Fi drone, 720p front camera, visual
  positioning system via a downward camera. **No GPS**: all localization relies
  on vision.
- **Development machine** — CPU only (tested on an Intel i7-1255U).

## Installation

```bash
git clone <this-repo>
cd Smart-drone-DJI
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Then connect to the drone's Wi-Fi and run the step of your choice — each folder
documents its own command.

## Shared architecture

Every step shares a few principles, factored into [`common/`](common/):

- **Control by velocity, not by distance** — we fly through `send_rc_control`
  (non-blocking, ~20 Hz) rather than `move_forward` (blocking). It is the only
  interface compatible with automatic control.
- **Separate threads** — video, telemetry and heavy compute (inference) each run
  in their own thread so the control loop is never frozen.
- **Heartbeat** — the Tello lands on its own if it receives no command for ~15 s.
  The continuous control loop keeps it airborne.

---

## Documentation

A full step-by-step course — reproducing every mini-challenge from scratch — is
published on the [project site](#) *(GitHub Pages, coming soon)*.

## Author

Personal learning project in robotics and computer vision.
