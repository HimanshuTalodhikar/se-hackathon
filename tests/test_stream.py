import os
import sys
import time

import cv2


CAMERA_URL = os.environ.get("CAMERA_URL", "rtsp://host.docker.internal:8554/camera1")
TIMEOUT_SECONDS = int(os.environ.get("STREAM_TEST_TIMEOUT", "20"))


def main():
    deadline = time.time() + TIMEOUT_SECONDS
    capture = cv2.VideoCapture(CAMERA_URL, cv2.CAP_FFMPEG)
    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    try:
        while time.time() < deadline:
            ok, frame = capture.read()
            if ok and frame is not None:
                height, width = frame.shape[:2]
                print(f"OK: read frame size={width}x{height}")
                return 0
            time.sleep(0.5)
    finally:
        capture.release()

    print(f"FAIL: no frame read from {CAMERA_URL} within {TIMEOUT_SECONDS}s")
    return 1


if __name__ == "__main__":
    sys.exit(main())
