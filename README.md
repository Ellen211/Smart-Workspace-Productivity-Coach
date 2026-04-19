# Smart-Workspace-Productivity-Coach

## Notes
- Python 3.11 is required, mediapipe does not have ARM64 wheels for newer versions

## Setup

### 1 — Create Python 3.11 environment
```bash
conda create -n workspace python=3.11
```

### 2 — Auto-activate on startup
```bash
echo "conda activate workspace" >> ~/.bashrc
echo "export QT_QPA_PLATFORM=xcb" >> ~/.bashrc
source ~/.bashrc
```

### 3 — Install dependencies
```bash
pip install opencv-python numpy mediapipe==0.10.9
```


### Run Both Features Together

```bash
python3 run_productivity_coach.py
```

With Raspberry Pi camera via libcamerify:

```bash
libcamerify python3 run_productivity_coach.py
```

Optional TTS engine:

```bash
python3 run_productivity_coach.py --ttsEngine pico2wave --ttsLang en-US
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

