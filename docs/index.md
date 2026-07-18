# Smart Drone DJI — The Course

Welcome. This is a **hands-on course** that turns a cheap Wi-Fi drone — the
DJI Tello Talent — into a progressively smarter machine: it flies, then it
*sees*, then it *follows*, then it *recognizes*, and finally it *maps* the world
around it.

It is written the way I wish tutorials were written: not a wall of finished code,
but a **path**. At each step we ask a question — *"now that we can do X, how do
we get to Y?"* — look at the theory just enough to make a good decision, then
build the smallest thing that works and test it on a real drone.

!!! note "Who is this for?"
    Anyone who can read a little Python and wants to learn robotics and computer
    vision by building, not just reading. No GPU, no prior drone experience, no
    control-theory background required. We introduce each concept when we need it.

## What you will build

| # | Lesson | The question it answers |
|---|--------|-------------------------|
| 01 | [Manual control](lessons/01-manual-control.md) | How do we fly a drone from code, in real time, without the video freezing? |
| 02 | Object detection | How does the drone know *what* it is looking at? |
| 03 | Person following | How does it *react* to what it sees and move on its own? |
| 04 | Face recognition | How does it tell *who* is in front of it? |
| 05 | Marker navigation | How does it know *where it is* without GPS? |
| 06 | SLAM | How does it build a *map* while finding itself in it? |

## The hardware

- A **DJI Tello Talent (RoboMaster TT)**: Wi-Fi, a 720p front camera, and a
  downward camera for visual stabilization. Importantly, **no GPS** — so every
  bit of "where am I?" will have to come from vision. That constraint is what
  makes the later lessons interesting.
- A regular laptop. Everything runs on **CPU only**.

## How to follow along

Each lesson maps to one folder in the
[code repository](https://github.com/brouhane/Smart-drone-DJI). Read the lesson
here for the *why*, run the code there for the *how*. You can switch this whole
site between **English and French** with the language selector in the top bar.

Ready? → [Lesson 01: Manual control](lessons/01-manual-control.md)
