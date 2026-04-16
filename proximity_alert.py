import time
from datetime import datetime

from picarx import Picarx

from robot_hat.tts import TTS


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
    tts = TTS(engine='espeak') # worse quality but faster response
    # tts = TTS(engine='pico2wave', lang='en-US') # better quality but slower response
    # # Say something
    tts.say("Hello! I'm speaking now")
    try:
        while True:
            distance = read_distance_median()
            if distance is not None and 0 < distance < TOO_CLOSE_THRESHOLD_CM:
                print("you are too close! at ", datetime.now().strftime("%H:%M:%S"))
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        px.stop()


if __name__ == "__main__":
    main()