import time

from picarx import Picarx


MAX_DISTANCE = 100
TOO_CLOSE_THRESHOLD_CM = 45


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


def main():
    try:
        while True:
            distance = read_distance_median()
            if distance is not None and 0 < distance < TOO_CLOSE_THRESHOLD_CM:
                print("you are too close!")
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        px.stop()


if __name__ == "__main__":
    main()