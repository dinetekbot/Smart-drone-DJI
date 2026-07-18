"""Manual Tello control: non-blocking RC loop + live video + telemetry HUD.

Keys:
    Arrows       translate forward/back/left/right
    W / S        move up / down
    A / D        rotate (yaw) left / right
    T            take off
    L            land
    ESC          land and quit
"""

import logging
import threading
import time

import cv2
import pygame
from djitellopy import Tello

# djitellopy logs every rc command at INFO level: at 20 Hz it floods the console.
# Keep only warnings and errors.
Tello.LOGGER.setLevel(logging.WARNING)

# The loop runs at 20 Hz: the Tello expects a steady stream of RC commands.
# Slower feels choppy; faster saturates the Wi-Fi link.
LOOP_HZ = 20
SPEED = 60          # translation speed, on the Tello's -100..100 scale
YAW_SPEED = 80      # rotation speed
WINDOW_SIZE = (960, 720)

# The Tello answers 'ok' to takeoff as soon as it accepts it, not when it is done.
# Any rc command received during the climb overrides the automatic sequence and
# aborts it: we stay silent until it has stabilized.
TAKEOFF_SETTLE_S = 3.0


class Telemetry(threading.Thread):
    """Polls battery and height in the background.

    get_battery() and get_height() are blocking requests: called from the main
    loop they would drag it from 20 Hz down to ~2 Hz.
    """

    def __init__(self, tello, period=1.0):
        super().__init__(daemon=True)
        self.tello = tello
        self.period = period
        self.running = True
        self.battery = 0
        self.height = 0

    def run(self):
        while self.running:
            try:
                self.battery = self.tello.get_battery()
                self.height = self.tello.get_height()
            except Exception as e:
                print(f"[telemetry] {e}")
            time.sleep(self.period)

    def stop(self):
        self.running = False


class Flight:
    """Flight state, with non-blocking transitions.

    takeoff() and land() take several seconds and block until the drone replies:
    running them from the main loop would freeze the display. We run them in a
    throwaway thread and track the state here.

    RC commands are only emitted in the FLYING state, never during TAKING_OFF or
    LANDING, where the drone flies itself.
    """

    GROUND, TAKING_OFF, FLYING, LANDING = "GROUND", "TAKING OFF", "FLYING", "LANDING"

    def __init__(self, tello):
        self.tello = tello
        self.state = self.GROUND

    def takeoff(self):
        if self.state != self.GROUND:
            return
        self.state = self.TAKING_OFF

        def run():
            try:
                self.tello.takeoff()
                # The 'ok' arrives before the climb is finished: let the drone
                # complete and settle before we take control back.
                time.sleep(TAKEOFF_SETTLE_S)
                self.state = self.FLYING
            except Exception as e:
                print(f"[takeoff] failed: {e}")
                self.state = self.GROUND

        threading.Thread(target=run, daemon=True).start()

    def land(self):
        if self.state != self.FLYING:
            return
        self.state = self.LANDING

        def run():
            try:
                self.tello.land()
            except Exception as e:
                print(f"[land] failed: {e}")
            self.state = self.GROUND

        threading.Thread(target=run, daemon=True).start()

    @property
    def accepts_rc(self):
        return self.state == self.FLYING

    @property
    def airborne(self):
        return self.state in (self.TAKING_OFF, self.FLYING)


def read_commands(keys):
    """Turns the keyboard state into RC velocities.

    Returns (lr, fb, ud, yaw), each component in -100..100.
    """
    lr = fb = ud = yaw = 0

    if keys[pygame.K_LEFT]:
        lr = -SPEED
    elif keys[pygame.K_RIGHT]:
        lr = SPEED

    if keys[pygame.K_UP]:
        fb = SPEED
    elif keys[pygame.K_DOWN]:
        fb = -SPEED

    if keys[pygame.K_w]:
        ud = SPEED
    elif keys[pygame.K_s]:
        ud = -SPEED

    if keys[pygame.K_a]:
        yaw = -YAW_SPEED
    elif keys[pygame.K_d]:
        yaw = YAW_SPEED

    return lr, fb, ud, yaw


def draw_hud(surface, font, telemetry, fps, flight):
    lines = [
        f"Battery : {telemetry.battery}%",
        f"Height  : {telemetry.height} cm",
        f"FPS     : {fps:.1f}",
        f"State   : {flight.state}",
    ]
    for i, line in enumerate(lines):
        # Drop shadow: keeps the text readable over a bright video background.
        shadow = font.render(line, True, (0, 0, 0))
        surface.blit(shadow, (11, 11 + i * 24))
        label = font.render(line, True, (0, 255, 0))
        surface.blit(label, (10, 10 + i * 24))


def render(surface, frame, font, telemetry, fps, flight):
    # djitellopy gives BGR (OpenCV convention), pygame expects RGB.
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    frame = cv2.resize(frame, WINDOW_SIZE)
    # make_surface expects (width, height, 3) whereas an OpenCV array is indexed
    # (rows, columns, 3): hence swapping the first two axes.
    surface.blit(pygame.surfarray.make_surface(frame.swapaxes(0, 1)), (0, 0))
    draw_hud(surface, font, telemetry, fps, flight)
    pygame.display.flip()


def main():
    pygame.init()
    surface = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Tello")
    font = pygame.font.SysFont("monospace", 18, bold=True)

    tello = Tello()
    tello.connect()
    print(f"Battery at startup: {tello.get_battery()}%")

    tello.streamon()
    # get_frame_read() spawns its own decoding thread: frame_read.frame always
    # holds the latest received image, and reading it never blocks.
    frame_read = tello.get_frame_read()

    telemetry = Telemetry(tello)
    telemetry.start()

    flight = Flight(tello)
    clock = pygame.time.Clock()
    running = True

    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    # Takeoff and landing are one-shot actions: we handle them on
                    # the event, not on the key state, otherwise a held key would
                    # fire 20 takeoffs per second.
                    if event.key == pygame.K_t:
                        flight.takeoff()
                    elif event.key == pygame.K_l:
                        flight.land()
                    elif event.key == pygame.K_ESCAPE:
                        running = False

            if flight.accepts_rc:
                lr, fb, ud, yaw = read_commands(pygame.key.get_pressed())
                tello.send_rc_control(lr, fb, ud, yaw)

            frame = frame_read.frame
            if frame is not None:
                render(surface, frame, font, telemetry, clock.get_fps(), flight)

            clock.tick(LOOP_HZ)
    finally:
        # Whatever happens -- exception, Ctrl+C -- the drone lands.
        telemetry.stop()
        if flight.airborne:
            tello.send_rc_control(0, 0, 0, 0)
            tello.land()
        tello.streamoff()
        tello.end()
        pygame.quit()


if __name__ == "__main__":
    main()
