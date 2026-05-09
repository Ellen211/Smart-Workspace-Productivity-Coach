import argparse
import os
import threading
import time
import warnings

os.environ["GLOG_minloglevel"] = "2"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["QT_LOGGING_RULES"] = "qt.qpa.*=false"
warnings.filterwarnings("ignore", category=FutureWarning)

# Suppress C-level stderr noise (Qt fonts, mediapipe, XNNPACK)
_devnull = open(os.devnull, 'w')
os.dup2(_devnull.fileno(), 2)

from dotenv import load_dotenv
load_dotenv()

from proximity_alert import monitor_proximity
from slouch_detection import run as run_slouch_detection
from humidity_sensor import monitor_humidity, latest_reading as humidity_data
from llm_manager import ProductivityCoachLLM, SimpleCoachVoice

def main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--cameraId", type=int, default=None, help="Camera index for slouch detection")
    parser.add_argument("--frameWidth", type=int, default=640, help="Capture frame width for slouch detection")
    parser.add_argument("--frameHeight", type=int, default=480, help="Capture frame height for slouch detection")
    parser.add_argument("--scanAllCameras", action="store_true", help="Scan camera indices 0-4")
    parser.add_argument("--ttsEngine", default="espeak", choices=["espeak", "pico2wave"], help="TTS engine")
    parser.add_argument("--ttsLang", default="en-US", help="Language for pico2wave TTS")
    parser.add_argument("--llmInterval", type=int, default=60, help="Seconds between periodic LLM coaching tips")
    args = parser.parse_args()

    coach = ProductivityCoachLLM()
    voice = SimpleCoachVoice()

    # Shared slouch status so the LLM thread can read it
    slouch_state = {"status": "No data yet"}

    def get_slouch_status():
        return slouch_state["status"]
    
    def set_slouch_status(s):
        slouch_state["status"] = s

    last_coaching_time = {"t": 0}
    COACHING_COOLDOWN_SEC = 60

    def trigger_coaching_moment(sensor_status):
        """Fires immediately when a sensor event occurs (slouching, too close)."""
        now = time.time()
        if now - last_coaching_time["t"] < COACHING_COOLDOWN_SEC:
            return
        last_coaching_time["t"] = now

        temp = humidity_data.get("temperature_f")
        humidity = humidity_data.get("humidity")

        parts = [f"Sensor event: {sensor_status}"]
        if temp is not None and humidity is not None:
            parts.append(f"Room temperature: {temp}°F, humidity: {humidity}%")
            if humidity > 70:
                parts.append("High humidity detected.")
            elif humidity < 30:
                parts.append("Low humidity detected.")

        try:
            advice = coach.get_advice(" ".join(parts))
            voice.say(advice)
        except Exception as e:
            print(f"[Coach error]: {e}")

    stop_event = threading.Event()

    proximity_thread = threading.Thread(
        target=monitor_proximity,
        kwargs={
            "stop_event": stop_event,
            "callback": trigger_coaching_moment,
        },
        daemon=True,
    )

    humidity_thread = threading.Thread(
        target=monitor_humidity,
        kwargs={"stop_event": stop_event, "check_interval": 60},
        daemon=True,
    )

    llm_thread = threading.Thread(
        target=llm_coach_loop,
        kwargs={
            "stop_event": stop_event,
            "get_slouch_status": get_slouch_status,
            "coach": coach,
            "voice": voice,
            "interval": args.llmInterval,
        },
        daemon=True,
    )

    proximity_thread.start()
    humidity_thread.start()
    llm_thread.start()

    try:
        run_slouch_detection(
            camera_id=args.cameraId,
            width=args.frameWidth,
            height=args.frameHeight,
            scan_all=args.scanAllCameras,
            on_status_change=set_slouch_status,
            callback=trigger_coaching_moment,
        )
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        try:
            proximity_thread.join(timeout=2.0)
            humidity_thread.join(timeout=2.0)
            llm_thread.join(timeout=2.0)
        except KeyboardInterrupt:
            pass

def llm_coach_loop(stop_event, get_slouch_status, coach, voice, interval=60):
    """
    Periodically builds a sensor summary and gets LLM advice.

    Args:
        stop_event: threading.Event to signal loop termination
        get_slouch_status: function that returns current slouch status
        coach: instance of ProductivityCoachLLM for generating advice
        voice: instance of SimpleCoachVoice for TTS output
        interval: time in seconds between advice updates
    """
    while not stop_event.is_set():
        time.sleep(interval)
        if stop_event.is_set():
            break

        temp = humidity_data.get("temperature_f")
        humidity = humidity_data.get("humidity")
        slouch_status = get_slouch_status()

        parts = [f"Posture status: {slouch_status}"]
        if temp is not None and humidity is not None:
            parts.append(f"Room temperature: {temp}°F, humidity: {humidity}%")
            if humidity > 70:
                parts.append("High humidity detected.")
            elif humidity < 30:
                parts.append("Low humidity detected.")
        else:
            parts.append("Humidity sensor data not yet available.")

        sensor_summary = " ".join(parts)
        advice = coach.get_advice(sensor_summary)
        voice.say(advice)


if __name__ == "__main__":
    main()