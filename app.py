import cv2
import threading
import time
import os
import requests
from datetime import datetime
from ultralytics import YOLO
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

print("AI Surveillance System Started", flush=True)

CAMERAS = {
    "phone1": "http://11.11.4.122:8080/video",
    "phone2": "http://11.11.4.96:8080/video",
}

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"
OLLAMA_MODEL = "llama3.2"

os.makedirs("detections", exist_ok=True)

model = YOLO("yolov8n.pt")

app = FastAPI()

app.mount("/detections", StaticFiles(directory="detections"), name="detections")

camera_status = {}

for cam in CAMERAS:
    camera_status[cam] = {
        "status": "Starting",
        "latest_image": "",
        "objects": "None",
        "ai_summary": "Waiting for analysis...",
        "last_updated": "Not yet"
    }


def ask_ollama(camera_name, detected_objects):
    prompt = f"""
You are an AI surveillance assistant.

Camera: {camera_name}

Detected objects:
{detected_objects}

Explain the scene in simple words.
Mention if anything needs attention.
Keep it short.
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False
            },
            timeout=60
        )

        if response.status_code == 200:
            return response.json().get("response", "No response from Ollama")
        return f"Ollama error: {response.status_code}"

    except Exception as e:
        return f"Ollama connection failed: {e}"


def process_camera(name, url):
    while True:
        print(f"[{name}] Trying to connect...", flush=True)
        camera_status[name]["status"] = "Connecting"

        cap = cv2.VideoCapture(url)

        if not cap.isOpened():
            print(f"[{name}] Connection failed. Retrying...", flush=True)
            camera_status[name]["status"] = "Connection Failed"
            time.sleep(5)
            continue

        print(f"[{name}] Connected successfully", flush=True)
        camera_status[name]["status"] = "Connected"

        frame_count = 0

        while True:
            ret, frame = cap.read()

            if not ret:
                print(f"[{name}] Frame failed. Reconnecting...", flush=True)
                camera_status[name]["status"] = "Reconnecting"
                cap.release()
                break

            frame_count += 1

            results = model(frame, verbose=False)
            annotated_frame = results[0].plot()

            detected = []

            for box in results[0].boxes:
                class_id = int(box.cls[0])
                label = model.names[class_id]
                confidence = float(box.conf[0])
                detected.append(f"{label} ({confidence:.2f})")

            detected_text = ", ".join(detected) if detected else "No objects detected"

            filename = f"{name}_latest.jpg"
            filepath = f"detections/{filename}"
            cv2.imwrite(filepath, annotated_frame)

            camera_status[name]["latest_image"] = f"/detections/{filename}"
            camera_status[name]["objects"] = detected_text
            camera_status[name]["last_updated"] = datetime.now().strftime("%H:%M:%S")

            print(f"[{name}] Saved detection image", flush=True)

            if frame_count % 5 == 0:
                ai_summary = ask_ollama(name, detected_text)
                camera_status[name]["ai_summary"] = ai_summary

                print(f"[{name}] AI Summary: {ai_summary}", flush=True)

            time.sleep(1)


@app.get("/", response_class=HTMLResponse)
def dashboard():
    html = """
    <html>
    <head>
        <title>AI Surveillance Dashboard</title>
        <meta http-equiv="refresh" content="3">
        <style>
            body {
                font-family: Arial;
                background: #111827;
                color: white;
                padding: 20px;
            }
            h1 {
                color: #38bdf8;
            }
            .grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(450px, 1fr));
                gap: 20px;
            }
            .card {
                background: #1f2937;
                border-radius: 12px;
                padding: 15px;
                box-shadow: 0 0 12px rgba(0,0,0,0.4);
            }
            img {
                width: 100%;
                border-radius: 10px;
                border: 2px solid #38bdf8;
            }
            .status {
                color: #22c55e;
                font-weight: bold;
            }
            .objects {
                color: #facc15;
            }
            .summary {
                color: #e5e7eb;
                background: #374151;
                padding: 10px;
                border-radius: 8px;
            }
        </style>
    </head>
    <body>
        <h1>AI Surveillance Dashboard</h1>
        <div class="grid">
    """

    for name, data in camera_status.items():
        image_html = ""

        if data["latest_image"]:
            image_html = f'<img src="{data["latest_image"]}?t={time.time()}">'

        html += f"""
        <div class="card">
            <h2>{name}</h2>
            <p>Status: <span class="status">{data["status"]}</span></p>
            <p>Last Updated: {data["last_updated"]}</p>
            <p class="objects">Detected Objects: {data["objects"]}</p>
            <p class="summary"><b>llama3.2 Summary:</b><br>{data["ai_summary"]}</p>
            {image_html}
        </div>
        """

    html += """
        </div>
    </body>
    </html>
    """

    return html


def start_camera_threads():
    for name, url in CAMERAS.items():
        thread = threading.Thread(
            target=process_camera,
            args=(name, url),
            daemon=True
        )
        thread.start()


if __name__ == "__main__":
    start_camera_threads()
    uvicorn.run(app, host="0.0.0.0", port=8000)