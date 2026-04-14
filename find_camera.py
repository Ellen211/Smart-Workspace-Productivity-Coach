import cv2

for i in range(5):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        ret, frame = cap.read()
        print(f"Camera index {i}: {'working' if ret else 'opened but no frames'}")
        cap.release()
    else:
        print(f"Camera index {i}: not found")
        