# Lesson 01 — Manual control

![The drone flying under keyboard control](../assets/01-manual-control.gif)

## Where we are

We can already connect to the Tello and pull its video stream. In a few lines,
a window shows what the drone sees:

```python
from djitellopy import Tello

tello = Tello()
tello.connect()
tello.streamon()
frame = tello.get_frame_read().frame   # the latest camera image
```

That feels like a lot — but notice we have only *read* from the drone. It has not
moved a millimetre. So here is the real question of this lesson:

!!! question "The question"
    Now that we can see through the drone's camera, **how do we make it move** —
    from our code, in real time, without the video freezing?

The answer is less obvious than it looks, and getting it right is what makes
every later lesson (following a person, navigating, mapping) even possible.

## A drone is a real-time system

Before touching the API, one idea to keep in mind. A drone in the air is never
"done". Gravity pulls, air moves it, the battery sags. To stay controlled it has
to be *told what to do continuously*, not once.

This is the mental model of a **control loop**: a program that runs the same
short cycle over and over, many times per second —

```
loop, ~20 times per second:
    read what's happening   (keys, sensors, camera)
    decide what to do
    send it to the drone
```

The rate matters. Too slow and control feels laggy and jerky; too fast and we
flood the Wi-Fi link. Around **20 times per second (20 Hz)** is a good balance
for the Tello, and we will build our whole program around a loop at that rate.

## First instinct — and why it fails

Browse the djitellopy API and you find inviting methods:

```python
tello.move_forward(30)   # move 30 cm forward
tello.rotate_clockwise(90)
```

They read like plain English, so it is tempting to build the whole thing from
them. Try it, though, and the video stutters and the controls feel dead. Why?

Because these commands are **blocking**. When you call `move_forward(30)`, the
line does not return until the drone has physically travelled its 30 cm — around
two seconds. During those two seconds your program is *stuck on that line*. It
cannot read the keyboard, cannot refresh the video, cannot do anything.

!!! info "Concept — blocking vs non-blocking"
    A **blocking** call waits for the work to finish before giving control back
    to your program. A **non-blocking** call returns immediately, and the work
    happens in the background. A real-time loop can only use non-blocking calls:
    the moment one call blocks, the whole loop stalls.

There is a deeper problem, too. `move_forward(30)` commands a *distance*. But an
automatic controller — the thing that will later keep a person centred in frame —
does not think in distances. It thinks: *"the target is drifting left, so apply a
little leftward speed, right now."* Distances are the wrong language entirely.

## The right primitive — fly by velocity

The Tello exposes a second, very different way to fly:

```python
tello.send_rc_control(left_right, forward_back, up_down, yaw)
```

Each argument is a **velocity** from `-100` to `100`. It does not mean "go this
far". It means "**right now**, your forward speed is 60 out of 100, your yaw is
0, ...". The call returns instantly, and you resend it every loop iteration.
The drone moves as long as you keep asking; it slows when you send smaller
numbers; it holds still when you send zeros.

This flips the mental model from *position* to *velocity*, and that is exactly
the interface an automatic controller needs. Keep this line in mind — it is the
single most important reason we start the whole project here:

```python
# 20 times per second, we translate intent into velocities and send them:
lr, fb, ud, yaw = read_commands(pygame.key.get_pressed())
tello.send_rc_control(lr, fb, ud, yaw)
```

Turning key presses into those four numbers is now just a small lookup — arrow
keys to `lr`/`fb`, `W`/`S` to `ud`, `A`/`D` to `yaw`.

## But then — what keeps the video alive?

Here is the next question the design forces on us. Our loop now spends its time
sending RC commands. Meanwhile the camera is producing ~30 images per second,
and reading the battery takes its own sweet time (about 50 ms per request,
because it is a round-trip over Wi-Fi). If the loop tried to do everything in
sequence, the slow parts would drag the whole thing below 20 Hz.

The answer is **threads**: run the slow or independent jobs on the side, so the
control loop stays lean.

!!! info "Concept — threads"
    A thread is a second line of execution running "at the same time" as your
    main one. We use them to isolate anything that blocks or ticks at its own
    pace, so it can't hold up the control loop.

For this lesson we end up with three:

| Thread | Job | Why it's separate |
|--------|-----|-------------------|
| Main | keyboard → velocities → display | must stay at a smooth 20 Hz |
| Video | decode the H.264 stream | djitellopy already runs this for us; `frame_read.frame` is always the latest image |
| Telemetry | read battery & height once a second | each read blocks ~50 ms — poison for the main loop |

The video thread is a nice surprise: `get_frame_read()` starts it for you, so
reading the newest frame never blocks. The telemetry thread is one we add
ourselves — the battery doesn't change in 50 ms, so polling it once a second is
plenty, and it stays out of the loop's way.

## The heartbeat — or the drone lands on you

The first time you fly, you will likely hit a baffling bug: you take off, you
do nothing, and about 15 seconds later the drone quietly lands itself.

That is not a crash. It is a **safety failsafe**. The Tello assumes that if it
stops hearing from its pilot for ~15 seconds, the link is lost — so it lands
rather than fly away. The subtle part: *reading* a sensor does not count as
"hearing from the pilot". Only an actual **command** (`send_rc_control`) resets
the timer.

Our loop already fixes this for free — because we send an RC command *every*
iteration, even when no key is pressed:

```python
lr, fb, ud, yaw = read_commands(...)   # all zeros if nothing is pressed
tello.send_rc_control(lr, fb, ud, yaw) # 'rc 0 0 0 0' still counts as a command
```

So the continuous control loop doubles as a **heartbeat** that keeps the drone
alive. This is also why a blocking call is dangerous in flight: if your program
froze for 15 seconds on some slow line, the heartbeat would stop and the drone
would land mid-manoeuvre.

## Takeoff is not instant — model the state

One last piece of reality. When you call `takeoff()`, the drone answers `ok`
almost immediately — but it means *"I accept"*, not *"I'm done climbing"*. The
actual climb takes two to three seconds, during which the drone runs its own
automatic sequence.

If, in that window, we start blasting it with `rc 0 0 0 0` at 20 Hz, we override
that automatic sequence and the takeoff **aborts** — the motors spin up, then
die. (This is a real bug we hit; it is worth internalizing.)

The fix is to be honest about the fact that a flying drone is in one of several
**states**, and to only send velocity commands in the right one:

```
GROUND ──T──▶ TAKING OFF ──(settle ~3s)──▶ FLYING ──L──▶ LANDING ──▶ GROUND
                  │                            │
             send nothing                 send rc every loop
```

We only emit RC while `FLYING`. During `TAKING OFF` and `LANDING`, the drone
flies itself and we stay quiet. Modelling this as an explicit state machine —
rather than a single `is_flying` boolean — is what makes the takeoff reliable.

!!! tip "A small but important detail"
    Takeoff and landing are **one-shot actions** — you press `T` once. Read them
    from key *events*, not from the key *state*. If you read the held-down state
    in a 20 Hz loop, one half-second press would fire ten takeoff commands.

## The HUD — see what the drone feels

Finally, we draw the telemetry on top of the video: battery, height, the current
FPS, and the flight state. It is not decoration — when something goes wrong, the
HUD is how you tell *overheating* from *low battery* from *a stalled loop* at a
glance. Good instrumentation is part of good control.

## Run it

```bash
cd 01-manual-control
python3 fly.py
```

Fly *without taking off* first: confirm the video shows and the HUD reads ~20
FPS. Then `T` to take off, arrows to move, `A`/`D` to turn, `L` or `ESC` to land.

## What we learned

- A drone is a **real-time system**: control it with a continuous loop, not
  one-off commands.
- Fly by **velocity** (`send_rc_control`), not by distance — non-blocking, and
  the right language for automation.
- Push slow or independent work onto **threads** so the loop stays smooth.
- The loop is also a **heartbeat**; without it the drone lands itself.
- Model flight as a **state machine** so takeoff and landing stay reliable.

## What's next

We can fly, and we can see. In the next lesson we make the drone understand
*what* it sees — real-time object detection with YOLO — and we meet the same
tension again: the detector is too slow for the loop, so we will reach, once
more, for a thread.

→ Lesson 02 — Object detection *(coming soon)*
