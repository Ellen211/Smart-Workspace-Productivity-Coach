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

### Slouch Detection
```bash
python3 slouch_detection.py
```