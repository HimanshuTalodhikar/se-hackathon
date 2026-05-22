import os
import sys
import time

import cv2


CAMERA_NAME = os.environ.get("CAMERA_NAME", "camera")
CAMERA_URL = os.environ.get("CAMERA_URL", "rtsp://host.docker.internal:8554/camera1")
RECONNECT_DELAY = int(os.environ.get("RECONNECT_DELAY", "5"))
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "10"))
FRAME_LOG_INTERVAL = int(os.environ.get("FRAME_LOG_INTERVAL", "30"))
EXIT_AFTER_FRAMES = int(os.environ.get("EXIT_AFTER_FRAMES", "0"))


def log(level, message):
    print(f"[{level}] [{CAMERA_NAME}] {message}", flush=True)


def connect_to_camera(url, attempt):
    log("INFO", f"Connecting to {url} (attempt {attempt + 1})")
    capture = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not capture.isOpened():
        capture.release()
        return None

    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    log("OK", f"Connected. fps={fps:.1f} initial_size={width}x{height}")
    return capture


def process_frame(frame, frame_count):
    """Hook for AI/ML processing."""
    if frame_count % FRAME_LOG_INTERVAL == 0:
        height, width = frame.shape[:2]
        log("FRAME", f"#{frame_count} size={width}x{height}")


def read_stream():
    retries = 0

    while retries < MAX_RETRIES:
        capture = connect_to_camera(CAMERA_URL, retries)
        if capture is None:
            retries += 1
            log("WARN", f"Connection failed. Retrying in {RECONNECT_DELAY}s")
            time.sleep(RECONNECT_DELAY)
            continue

        retries = 0
        frame_count = 0

        while True:
            ok, frame = capture.read()
            if not ok:
                log("WARN", "Stream lost. Reconnecting")
                capture.release()
                break

            frame_count += 1
            process_frame(frame, frame_count)
            if EXIT_AFTER_FRAMES and frame_count >= EXIT_AFTER_FRAMES:
                log("OK", f"Read {frame_count} frames. Exiting")
                capture.release()
                return 0

    log("ERROR", "Max retries exceeded")
    return 1


if __name__ == "__main__":
    sys.exit(read_stream())
