import time
from datetime import datetime
import threading

from picarx import Picarx

MAX_DISTANCE = 100
TOO_CLOSE_THRESHOLD_CM = 45
TOO_CLOSE_DURATION_SEC = 5
TOO_CLOSE_MESSAGE = "You should maintain a normal distance from your screen"

# Initialize the PicarX
px = Picarx()

def read_distance_median(samples=7, delay=0.02):
    """Read multiple ultrasonic values and return the median of valid readings."""
    vals = []
    for _ in range(samples):
        distance = px.ultrasonic.read()
        if distance is not None and 0 < distance <= MAX_DISTANCE:
            vals.append(distance)
        time.sleep(delay)

    if not vals:
        return None

    vals.sort()
    return vals[len(vals) // 2]


def monitor_proximity(stop_event=None, poll_interval=0.1, callback=None):
    """Continuously monitor distance and trigger alerts when too close for too long."""
    if stop_event is None:
        stop_event = threading.Event()
        owns_stop_event = True
    else:
        owns_stop_event = False

    too_close_start = None
    warning_spoken = False
    last_print_time = 0

    try:
        while not stop_event.is_set():
            distance = read_distance_median()
            if distance is not None and 0 < distance < TOO_CLOSE_THRESHOLD_CM:
                if too_close_start is None:
                    too_close_start = time.time()
                    warning_spoken = False
                now = time.time()
                if now - last_print_time >= 1.0:
                    print("you are too close! at ", datetime.now().strftime("%H:%M:%S"))
                    last_print_time = now

                elapsed = time.time() - too_close_start
                if elapsed >= TOO_CLOSE_DURATION_SEC and not warning_spoken:
                    if callback:
                        callback("The user is leaning too close to the screen.")
                    warning_spoken = True
            else:
                too_close_start = None
                warning_spoken = False
            time.sleep(poll_interval)
    except KeyboardInterrupt:
        if owns_stop_event:
            stop_event.set()
    finally:
        px.stop()

def main():
    monitor_proximity()


if __name__ == "__main__":
    main()