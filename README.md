# Smart-Workspace-Productivity-Coach

## Notes
- Python 3.9-3.11 is required, mediapipe does not have ARM64 wheels for newer versions

## Setup

### 1 — Create Python 3.9 environment
Best for compatibility with Sunfounder Picar-X

```bash
conda create -n workspace python=3.9
```

### 2 — Auto-activate on startup
```bash
echo "conda activate workspace" >> ~/.bashrc
echo "export QT_QPA_PLATFORM=xcb" >> ~/.bashrc
source ~/.bashrc
```

### 3 — Install dependencies
```bash
conda activate workspace
```

```bash
pip install opencv-python numpy mediapipe==0.10.9
```
```bash
cd ~/
git clone -b 2.5.x https://github.com/sunfounder/robot-hat.git --depth 1
cd robot-hat
sudo $(which python3) install.py
```

```bash
cd ~/
git clone -b 2.1.x https://github.com/sunfounder/picar-x.git --depth 1
cd picar-x
sudo $(which pip3) install . --break
```

```bash
python -m pip install -U pip setuptools wheel
python -m pip install ~/robot-hat
```

```bash
python -m pip install -U pip setuptools wheel
python -m pip install ~/robot-hat
python -m pip install gpiozero RPi.GPIO smbus2
python -m pip install pyaudio
python -m pip install lgpio
```

```bash
pip install google-genai
pip install python-dotenv
```

Create API key for GenAI:
    1. Go to the Google AI Studio. (https://aistudio.google.com/)
    2. Create a new API Key.
    3. To keep this key secure create '.env' file and add 'GEMINI_API_KEY=your_actual_key_here_without_quotes' paste your key.

Ensure that audio actually plays

```bash
cd ~/robot-hat
sudo bash i2samp.sh
```

### Run Both Features Together

```bash
python3 run_productivity_coach.py
```

With Raspberry Pi camera via libcamerify:

```bash
libcamerify python3 run_productivity_coach.py
```

With external camera via libcamerify:
```bash
libcamerify run_productivity_coach.py --cameraId 1
```

Optional TTS engine:

```bash
python3 run_productivity_coach.py --ttsEngine pico2wave --ttsLang en-US
```

With Raspberry Pi camera via libcamerify:

```bash
libcamerify python3 run_productivity_coach.py --ttsEngine pico2wave --ttsLang en-US
```

### Camera Modes (Raspberry Pi + USB)

Commands:

Raspberry Pi camera:

```bash
libcamerify python3 slouch_detection.py --cameraId 0
```

USB webcam on Raspberry Pi (known index):

```bash
python3 slouch_detection.py --cameraId 0
```

USB webcam on Raspberry Pi (unknown index, scan 0-4):

```bash
python3 slouch_detection.py --scanAllCameras
```

- Default behavior is camera index `0`
- `--scanAllCameras` is useful for USB webcams but is not recommended with `libcamerify`
- If a camera opens but no frames appear, set `--cameraId` explicitly

### DHT22 Humidity Sensor Setup

The project uses a DHT22 sensor to measure room temperature and humidity.

Wire the DHT22 to an open digital port (0-3), preferabbly port 0 since this is what the code is setup for.

Example using digital port D0:

```text
DHT22      PiCar-X D0

OUT   ->   Sig
+     ->   3V3
-     ->   GND