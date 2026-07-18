"""Takeoff diagnostic, isolated from everything else.

No pygame, no video, no rc commands: only connect / takeoff / land.
If takeoff fails here, the problem is not in fly.py.

Usage:
    python3 diag_takeoff.py          # 1 attempt
    python3 diag_takeoff.py 3        # 3 attempts in a row
"""

import logging
import sys
import time

from djitellopy import Tello

logging.basicConfig(
    format="%(asctime)s.%(msecs)03d  %(message)s",
    datefmt="%H:%M:%S",
    level=logging.INFO,
    force=True,
)

HOVER_S = 8          # observation time while airborne, without any command
SETTLE_BETWEEN_S = 5  # pause between two attempts


def dump_state(tello, tag):
    """Prints the sensors that explain a refused takeoff."""
    try:
        logging.info(
            "[%s] batt=%s%%  temp=%s-%s C  height=%scm  tof=%scm  baro=%.2f",
            tag,
            tello.get_battery(),
            tello.get_lowest_temperature(),
            tello.get_highest_temperature(),
            tello.get_height(),
            tello.get_distance_tof(),
            tello.get_barometer(),
        )
        # A drone sitting tilted aborts takeoff: pitch and roll should be close
        # to 0 on the ground.
        logging.info(
            "[%s] attitude  pitch=%s  roll=%s  yaw=%s",
            tag, tello.get_pitch(), tello.get_roll(), tello.get_yaw(),
        )
    except Exception as e:
        logging.error("[%s] cannot read state: %s", tag, e)


def attempt(tello, n):
    logging.info("=" * 60)
    logging.info("ATTEMPT %d", n)
    dump_state(tello, "before")

    t0 = time.time()
    try:
        tello.takeoff()
    except Exception as e:
        logging.error(">>> takeoff raised after %.1fs: %s", time.time() - t0, e)
        return False
    logging.info(">>> takeoff returned in %.1fs", time.time() - t0)

    # We observe WITHOUT sending anything: the drone is supposed to hold the
    # hover by itself. If height drops to 0 here, nothing in software pushed it.
    for i in range(HOVER_S):
        time.sleep(1)
        try:
            h = tello.get_height()
            logging.info("    t+%ds  height=%scm  batt=%s%%", i + 1, h, tello.get_battery())
        except Exception as e:
            logging.error("    t+%ds  cannot read: %s", i + 1, e)

    dump_state(tello, "after")

    try:
        tello.land()
        logging.info(">>> landing OK")
    except Exception as e:
        logging.error(">>> landing failed: %s", e)
        return False
    return True


def main():
    tries = int(sys.argv[1]) if len(sys.argv) > 1 else 1

    tello = Tello()
    tello.connect()
    logging.info("SDK version: %s", tello.query_sdk_version())

    try:
        for n in range(1, tries + 1):
            attempt(tello, n)
            if n < tries:
                time.sleep(SETTLE_BETWEEN_S)
    finally:
        try:
            tello.land()  # safety net if we exit while airborne
        except Exception:
            pass
        tello.end()


if __name__ == "__main__":
    main()
