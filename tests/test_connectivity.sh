#!/usr/bin/env bash
set -euo pipefail

CAMERA_URL="${CAMERA_URL:-rtsp://host.docker.internal:8554/camera1}"
MEDIAMTX_API="${MEDIAMTX_API:-http://localhost:9997/v3/paths/list}"

echo "== Docker to WSL Camera Connectivity Tests =="

echo "[1/4] Checking MediaMTX API from WSL/local shell"
if curl -fsS "${MEDIAMTX_API}" >/dev/null; then
  echo "OK: MediaMTX API responded"
else
  echo "FAIL: MediaMTX API did not respond at ${MEDIAMTX_API}"
  exit 1
fi

echo "[2/4] Checking Docker host gateway DNS"
docker run --rm --add-host=host.docker.internal:host-gateway alpine \
  sh -c "getent hosts host.docker.internal && ping -c 1 host.docker.internal"

echo "[3/4] Checking RTSP stream from a Docker container"
docker run --rm --add-host=host.docker.internal:host-gateway linuxserver/ffmpeg \
  -rtsp_transport tcp \
  -i "${CAMERA_URL}" \
  -t 5 \
  -f null -

echo "[4/4] Checking application frame read"
docker compose run --rm -e MAX_RETRIES=1 -e EXIT_AFTER_FRAMES=30 camera_1

echo "All connectivity tests completed."
