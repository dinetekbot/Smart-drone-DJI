"""Spontaneous-landing diagnostic.

Keeps the rc heartbeat alive (so the drone CANNOT land because of the software
failsafe) and logs temperature / battery / height every second. If the drone
lands anyway, the last line before the height drop reveals the drone-side cause:
overheating, battery, or loss of stabilization.

No pygame, no video: flight + telemetry only.
"""

import logging
import threading
import time

from djitellopy import Tello

logging.basicConfig(
    format="%(asctime)s.%(msecs)03d  %(message)s",
    datefmt="%H:%M:%S", level=logging.INFO, force=True,
)
Tello.LOGGER.setLevel(logging.WARNING)  # silence the rc command spam

MAX_HOVER_S = 40


def heartbeat(tello, stop):
    """Sends rc 0 0 0 0 at 20 Hz to prevent the software failsafe."""
    while not stop.is_set():
        tello.send_rc_control(0, 0, 0, 0)
        time.sleep(0.05)


def main():
    tello = Tello()
    tello.connect()
    logging.info("initial battery: %s%%", tello.get_battery())

    tello.takeoff()
    time.sleep(3)  # let the climb stabilize

    stop = threading.Event()
    hb = threading.Thread(target=heartbeat, args=(tello, stop), daemon=True)
    hb.start()

    landed_by_itself = False
    try:
        for t in range(MAX_HOVER_S):
            h = tello.get_height()
            logging.info(
                "t+%2ds  height=%3dcm  batt=%3d%%  temp=%d-%d C",
                t, h, tello.get_battery(),
                tello.get_lowest_temperature(), tello.get_highest_temperature(),
            )
            # Zero height while we never commanded a landing: the drone put
            # itself down.
            if t > 2 and h <= 5:
                logging.warning(">>> the drone landed BY ITSELF at t+%ds", t)
                landed_by_itself = True
                break
            time.sleep(1)
    finally:
        stop.set()
        time.sleep(0.1)
        if not landed_by_itself:
            tello.land()
        tello.end()


if __name__ == "__main__":
    main()
