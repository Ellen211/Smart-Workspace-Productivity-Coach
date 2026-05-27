import board
import adafruit_dht
import time

# =========================
# CHANGE THIS IF NEEDED
# =========================
# Plug the DHT22 humidity sensor into an open digital port.
# If that port is already being used, choose another digital port
# and update DHT_PIN below.

# Digital 0 = board.D17
# Digital 1 = board.D18
# Digital 2 = board.D27
# Digital 3 = board.D22
DHT_PIN = board.D17

# Initialize
_dht = adafruit_dht.DHT22(DHT_PIN, use_pulseio=False) # use_pulseio=False for Raspberry Pi 4 and later to avoid RuntimeError: No module named 'pulseio'

# Shared state — other modules can read this
latest_reading = {"temperature_f": None, "humidity": None}

def read_humidity(retries=5, delay=2):
    for _ in range(retries):
        try:
            temp_c = _dht.temperature
            humidity = _dht.humidity

            if temp_c is not None and humidity is not None:
                temp_f = temp_c * 9 / 5 + 32
                return {
                    "temperature_f": round(temp_f, 1),
                    "humidity": round(humidity, 1)
                }

        except RuntimeError:
            pass

        time.sleep(delay)

    return None

def monitor_humidity(stop_event, check_interval=60):
    while not stop_event.is_set():
        data = read_humidity()
        if data:
            latest_reading["temperature_f"] = data["temperature_f"]
            latest_reading["humidity"] = data["humidity"]
            temp = data["temperature_f"]
            humidity = data["humidity"]
            print(f"[Humidity] {humidity}% | {temp}°F")

            if humidity > 70:
                print("[Alert] High humidity — may cause fatigue")
            elif humidity < 30:
                print("[Alert] Low humidity — stay hydrated")

        stop_event.wait(check_interval)