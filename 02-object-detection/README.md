# Step 02 — Object detection (YOLO) 🚧

**Goal:** detect in real time the objects seen by the drone using YOLOv8n, on
CPU, without dropping the video stream.

**Key idea:** inference is too slow for the video loop → we offload it to a
**dedicated thread** that processes the latest available frame, while the
display keeps running at 20 Hz with the last known detections.

**Skills:** YOLOv8 (ultralytics), real-time inference, CPU threading,
resolution / FPS trade-off.

_In development._
