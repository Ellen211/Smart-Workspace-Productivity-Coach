import board
import adafruit_dht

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

def read_humidity():
    # Initialize sensor on selected pin
    dht = adafruit_dht.DHT22(DHT_PIN)

    try:
        # Read temperature (C) and humidity
        temp_c = dht.temperature
        humidity = dht.humidity

        # If read fails, return nothing
        if temp_c is None or humidity is None:
            return None

        # Convert to Fahrenheit
        temp_f = temp_c * 9 / 5 + 32

        # Return cleaned data
        return {
            "temperature_f": round(temp_f, 1),
            "humidity": round(humidity, 1)
        }

    except RuntimeError:
        # Sensor read errors are common
        return None

    finally:
        # Clean up sensor
        dht.exit()