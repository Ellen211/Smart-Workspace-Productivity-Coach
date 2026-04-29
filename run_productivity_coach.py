import argparse
import threading

from proximity_alert import monitor_proximity
from slouch_detection import run as run_slouch_detection
from humidity_sensor import monitor_humidity


def main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--cameraId", type=int, default=None, help="Camera index for slouch detection")
    parser.add_argument("--frameWidth", type=int, default=640, help="Capture frame width for slouch detection")
    parser.add_argument("--frameHeight", type=int, default=480, help="Capture frame height for slouch detection")
    parser.add_argument("--scanAllCameras", action="store_true", help="Scan camera indices 0-4")
    parser.add_argument("--ttsEngine", default="espeak", choices=["espeak", "pico2wave"], help="TTS engine")
    parser.add_argument("--ttsLang", default="en-US", help="Language for pico2wave TTS")
    args = parser.parse_args()

    stop_event = threading.Event()
    proximity_thread = threading.Thread(
        target=monitor_proximity,
        kwargs={
            "stop_event": stop_event,
            "tts_engine": args.ttsEngine,
            "tts_lang": args.ttsLang,
        },
        daemon=True,
    )

    humidity_thread = threading.Thread(
    target=monitor_humidity,
    kwargs={"stop_event": stop_event, "check_interval": 60},
    daemon=True,
    )

    proximity_thread.start()
    humidity_thread.start()

    try:
        run_slouch_detection(
            camera_id=args.cameraId,
            width=args.frameWidth,
            height=args.frameHeight,
            scan_all=args.scanAllCameras,
        )
    finally:
        stop_event.set()
        proximity_thread.join(timeout=2.0)
        humidity_thread.join(timeout=2.0)


if __name__ == "__main__":
    main()
