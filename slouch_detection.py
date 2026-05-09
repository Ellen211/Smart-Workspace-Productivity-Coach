import argparse
import subprocess
import threading
import time

import cv2
import mediapipe as mp
import numpy as np


class VideoStream:
    def __init__(self, src=0, width=640, height=480, backend=None):
        if backend is None:
            self.cap = cv2.VideoCapture(src)
        else:
            self.cap = cv2.VideoCapture(src, backend)

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

        self.grabbed, self.frame = False, None
        if self.cap.isOpened():
            try:
                self.grabbed, self.frame = self.cap.read()
            except cv2.error:
                self.grabbed, self.frame = False, None

        self.stopped = False

    def start(self):
        threading.Thread(target=self.update, daemon=True).start()
        return self

    def update(self):
        while not self.stopped:
            try:
                self.grabbed, self.frame = self.cap.read()
            except cv2.error:
                self.grabbed, self.frame = False, None
                time.sleep(0.01)

    def read(self):
        return self.grabbed, self.frame

    def stop(self):
        self.stopped = True
        if self.cap.isOpened():
            self.cap.release()

def find_camera(camera_id=None, width=640, height=480, scan_all=False):
    backend_candidates = [cv2.CAP_ANY]
    if hasattr(cv2, "CAP_V4L2"):
        backend_candidates.insert(0, cv2.CAP_V4L2)

    if camera_id is not None:
        camera_ids = [camera_id]
    elif scan_all:
        camera_ids = [0, 1, 2, 3, 4]
    else:
        # Default to camera 0 for Raspberry Pi/libcamerify compatibility.
        camera_ids = [0]

    def warmup_ok(stream, timeout_sec=1.5):
        deadline = time.time() + timeout_sec
        while time.time() < deadline:
            grabbed, frame = stream.read()
            if grabbed and frame is not None:
                return True
            time.sleep(0.02)
        return False

    for i in camera_ids:
        for backend in backend_candidates:
            stream = VideoStream(src=i, width=width, height=height, backend=backend)
            if not stream.cap.isOpened():
                stream.stop()
                continue

            stream.start()
            if warmup_ok(stream):
                backend_name = "CAP_V4L2" if backend == getattr(cv2, "CAP_V4L2", -1) else "CAP_ANY"
                print(f"Using camera index {i} ({backend_name})")
                return stream
            stream.stop()

    raise RuntimeError("No camera found. On Raspberry Pi, enable camera and verify /dev/video* is available.")

# Mediapipe
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils

# Thresholds
SLOUCH_THRESHOLD = 15       # degrees before calibration
CALIB_THRESHOLD = 10        # degrees after calibration
EAR_OFFSET = 30             # pixels to shift ear back
EAR_SMOOTH = 0.3
SHOULDER_SMOOTH = 0.05      # shoulder barely moves, acts like an anchor
SLOUCH_FRAMES = 15          # how many frames before we say ur slouching (~0.5s at 30fps)
POSTURE_WARNING_MESSAGE = "Maintain good posture!"
POSTURE_WARNING_COOLDOWN_SEC = 10

def main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--cameraId", type=int, default=None, help="Camera index. On Raspberry Pi with libcamerify, pass 0 explicitly for best reliability.")
    parser.add_argument("--frameWidth", type=int, default=640, help="Capture frame width.")
    parser.add_argument("--frameHeight", type=int, default=480, help="Capture frame height.")
    parser.add_argument("--scanAllCameras", action="store_true", help="Probe camera indices 0-4. Useful for USB webcams, but not recommended with libcamerify.")
    args = parser.parse_args()

    run(camera_id=args.cameraId, width=args.frameWidth, height=args.frameHeight, scan_all=args.scanAllCameras)

def speak_espeak_async(message):
    def _speak():
        try:
            subprocess.run(["espeak", message], check=False)
        except OSError:
            # espeak may not be installed on non-Raspberry Pi systems.
            pass

    threading.Thread(target=_speak, daemon=True).start()

def get_angle(shoulder, ear):
    # How far forward is the ear relative to shoulder
    dx = ear[0] - shoulder[0]
    dy = shoulder[1] - ear[1]
    if dy == 0:
        return 90.0
    return np.degrees(np.arctan2(abs(dx), dy))

def smooth(new, prev, factor):
    # Exponential moving avg
    if prev is None:
        return new
    x = int(prev[0] + factor * (new[0] - prev[0]))
    y = int(prev[1] + factor * (new[1] - prev[1]))
    return (x, y)

def get_coords(landmarks, idx, w, h):
    lm = landmarks[idx]
    return (int(lm.x * w), int(lm.y * h))

def which_side(landmarks):
    if landmarks[mp_pose.PoseLandmark.LEFT_EAR].visibility > landmarks[mp_pose.PoseLandmark.RIGHT_EAR].visibility:
        return mp_pose.PoseLandmark.LEFT_EAR, mp_pose.PoseLandmark.LEFT_SHOULDER
    return mp_pose.PoseLandmark.RIGHT_EAR, mp_pose.PoseLandmark.RIGHT_SHOULDER

def run(camera_id=None, width=640, height=480, scan_all=False, on_status_change=None, callback=None):
    stream = find_camera(camera_id=camera_id, width=width, height=height, scan_all=scan_all)
    time.sleep(1.0)

    with mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5) as pose:
        baseline = None
        prev_ear = None
        prev_shoulder = None
        slouch_count = 0
        last_posture_warning_time = 0.0
        last_status = None  # track last status to avoid redundant callbacks

        def maybe_update_status(new_status):
            # only call the callback if the status has changed to reduce noise
            nonlocal last_status
            if new_status != last_status:
                last_status = new_status
                if on_status_change:
                    on_status_change(new_status)

        while True:
            ret, frame = stream.read()
            if not ret or frame is None:
                continue

            h, w, _ = frame.shape
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            results = pose.process(rgb)
            status = "No pose detected"
            color = (0, 255, 0)
            angle = None

            if results.pose_landmarks:
                lms = results.pose_landmarks.landmark

                # check if theyre facing the camera instead of sideways
                ls = get_coords(lms, 11, w, h)
                rs = get_coords(lms, 12, w, h)
                spread = abs(ls[0] - rs[0]) / w

                if spread > 0.15:
                    status = "Please position camera to your side"
                    color = (0, 255, 255)
                    maybe_update_status(status)
                    cv2.putText(frame, status, (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
                    cv2.imshow("Slouch Detection", frame)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
                    continue

                ear_idx, sh_idx = which_side(lms)
                raw_ear = get_coords(lms, ear_idx, w, h)
                raw_sh = get_coords(lms, sh_idx, w, h)

                # Shift ear back a bit bc mediapipe puts it on the front of the ear
                d = -1 if raw_ear[0] > raw_sh[0] else 1
                raw_ear = (raw_ear[0] + d * EAR_OFFSET, raw_ear[1])


                # Smooth everything out so it doesnt jitter
                prev_ear = smooth(raw_ear, prev_ear, EAR_SMOOTH)
                prev_shoulder = smooth(raw_sh, prev_shoulder, SHOULDER_SMOOTH)

                angle = get_angle(prev_shoulder, prev_ear)

                # Draw the dots and lines
                cv2.line(frame, prev_shoulder, (prev_shoulder[0], prev_shoulder[1] - 150), (200, 200, 200), 1)
                cv2.circle(frame, prev_shoulder, 8, (255, 0, 0), -1)
                cv2.circle(frame, prev_ear, 8, (0, 0, 255), -1)
                cv2.line(frame, prev_shoulder, prev_ear, (255, 255, 0), 2)
                cv2.putText(frame, "Shoulder", (prev_shoulder[0] + 10, prev_shoulder[1]), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
                cv2.putText(frame, "Ear", (prev_ear[0] + 10, prev_ear[1]), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)

                # Check if slouching
                slouching = False
                if baseline is not None:
                    diff = angle - baseline
                    slouching = diff > CALIB_THRESHOLD
                else:
                    slouching = angle > SLOUCH_THRESHOLD

                if slouching:
                    slouch_count += 1
                else:
                    slouch_count = 0

                # Only show warning if theyve been slouching for a bit
                if slouch_count >= SLOUCH_FRAMES:
                    if baseline is not None:
                        status = f"SLOUCHING! +{angle - baseline:.1f} from baseline"
                    else:
                        status = f"SLOUCHING! Angle: {angle:.1f}"
                    color = (0, 0, 255)

                    now = time.time()
                    if now - last_posture_warning_time >= POSTURE_WARNING_COOLDOWN_SEC:
                        if callback:
                            callback("The user is slouching.")
                        else:
                            speak_espeak_async(POSTURE_WARNING_MESSAGE)
                        last_posture_warning_time = now
                else:
                    if baseline is not None:
                        status = f"Good posture (+{angle - baseline:.1f})"
                    else:
                        status = f"Good posture ({angle:.1f})"

            maybe_update_status(status)

            cv2.putText(frame, status, (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

            if baseline is None:
                hint = "'c' = calibrate | 'q' = quit"
            else:
                hint = f"baseline: {baseline:.1f} | 'c' = recalibrate | 'q' = quit"

            cv2.putText(frame, hint, (30, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

            cv2.imshow("Slouch Detection", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            if key == ord('c') and angle is not None:
                baseline = angle
                slouch_count = 0
                print(f"calibrated! baseline: {baseline:.1f}")


    stream.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()