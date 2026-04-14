import cv2
import mediapipe as mp
import numpy as np
import urllib.request
import os

# find the first camera that works
def find_camera():
    for i in range(5):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            ret, _ = cap.read()
            if ret:
                print(f"Using camera index {i}")
                return cap
            cap.release()
    print("no camera found!!")
    exit()

cap = find_camera()

# download the model if we dont have it yet
MODEL_PATH = "pose_landmarker_lite.task"
if not os.path.exists(MODEL_PATH):
    urllib.request.urlretrieve(
        "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task",
        MODEL_PATH
    )

# mediapipe
BaseOptions = mp.tasks.BaseOptions
PoseLandmarker = mp.tasks.vision.PoseLandmarker
PoseLandmarkerOptions = mp.tasks.vision.PoseLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

# thresholds
SLOUCH_THRESHOLD = 15       # degrees before calibration
CALIB_THRESHOLD = 10        # degrees after calibration
EAR_OFFSET = 30             # pixels to shift ear back
EAR_SMOOTH = 0.3
SHOULDER_SMOOTH = 0.05      # shoulder barely moves, acts like an anchor
SLOUCH_FRAMES = 15          # how many frames before we say ur slouching (~0.5s at 30fps)

def get_angle(shoulder, ear):
    # how far forward is the ear relative to shoulder
    dx = ear[0] - shoulder[0]
    dy = shoulder[1] - ear[1]
    if dy == 0:
        return 90.0
    return np.degrees(np.arctan2(abs(dx), dy))

def smooth(new, prev, factor):
    # exponential moving avg
    if prev is None:
        return new
    x = int(prev[0] + factor * (new[0] - prev[0]))
    y = int(prev[1] + factor * (new[1] - prev[1]))
    return (x, y)

def get_coords(landmarks, idx, w, h):
    lm = landmarks[idx]
    return (int(lm.x * w), int(lm.y * h))

def which_side(landmarks):
    # figure out which side is facing the camera
    if landmarks[11].visibility > landmarks[12].visibility:
        return 7, 11  # left ear, left shoulder
    return 8, 12      # right ear, right shoulder

options = PoseLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=VisionRunningMode.VIDEO,
    min_pose_detection_confidence=0.5,
    min_tracking_confidence=0.5,
)

# main loop
with PoseLandmarker.create_from_options(options) as landmarker:
    ts = 0
    baseline = None
    prev_ear = None
    prev_shoulder = None
    slouch_count = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        ts += 33  # roughly 30fps
        results = landmarker.detect_for_video(img, ts)

        status = "No pose detected"
        color = (0, 255, 0)

        if results.pose_landmarks:
            lms = results.pose_landmarks[0]

            # check if theyre facing the camera instead of sideways
            ls = get_coords(lms, 11, w, h)
            rs = get_coords(lms, 12, w, h)
            spread = abs(ls[0] - rs[0]) / w

            if spread > 0.15:
                status = "Please position camera to your side"
                color = (0, 255, 255)
                cv2.putText(frame, status, (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
                cv2.imshow("Slouch Detection", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                continue

            ear_idx, sh_idx = which_side(lms)
            raw_ear = get_coords(lms, ear_idx, w, h)
            raw_sh = get_coords(lms, sh_idx, w, h)

            # shift ear back a bit bc mediapipe puts it on the front of the ear
            d = -1 if raw_ear[0] > raw_sh[0] else 1
            raw_ear = (raw_ear[0] + d * EAR_OFFSET, raw_ear[1])

            # smooth everything out so it doesnt jitter
            prev_ear = smooth(raw_ear, prev_ear, EAR_SMOOTH)
            prev_shoulder = smooth(raw_sh, prev_shoulder, SHOULDER_SMOOTH)

            angle = get_angle(prev_shoulder, prev_ear)

            # draw the dots and lines
            cv2.line(frame, prev_shoulder, (prev_shoulder[0], prev_shoulder[1] - 150), (200,200,200), 1)
            cv2.circle(frame, prev_shoulder, 8, (255, 0, 0), -1)
            cv2.circle(frame, prev_ear, 8, (0, 0, 255), -1)
            cv2.line(frame, prev_shoulder, prev_ear, (255, 255, 0), 2)
            cv2.putText(frame, "Shoulder", (prev_shoulder[0]+10, prev_shoulder[1]), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,0,0), 1)
            cv2.putText(frame, "Ear", (prev_ear[0]+10, prev_ear[1]), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 1)

            # check if slouching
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

            # only show warning if theyve been slouching for a bit
            if slouch_count >= SLOUCH_FRAMES:
                if baseline is not None:
                    status = f"SLOUCHING! +{angle - baseline:.1f} from baseline"
                else:
                    status = f"SLOUCHING! Angle: {angle:.1f}"
                color = (0, 0, 255)
            else:
                if baseline is not None:
                    status = f"Good posture (+{angle - baseline:.1f})"
                else:
                    status = f"Good posture ({angle:.1f})"

        cv2.putText(frame, status, (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

        if baseline is None:
            hint = "'c' = calibrate | 'q' = quit"
        else:
            hint = f"baseline: {baseline:.1f} | 'c' = recalibrate | 'q' = quit"
        cv2.putText(frame, hint, (30, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200,200,200), 1)

        cv2.imshow("Slouch Detection", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('c') and results.pose_landmarks:
            baseline = angle
            slouch_count = 0
            print(f"calibrated! baseline: {baseline:.1f}")

cap.release()
cv2.destroyAllWindows()