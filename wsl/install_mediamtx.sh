#!/usr/bin/env bash
set -euo pipefail

USE_SIMULATOR_CONFIG=0
START_SIMULATOR=0
case "${1:-}" in
  --simulator-config)
    USE_SIMULATOR_CONFIG=1
    ;;
  --start-simulator)
    START_SIMULATOR=1
    ;;
  "")
    ;;
  *)
    echo "Usage: $0 [--simulator-config|--start-simulator]"
    exit 2
    ;;
esac

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INSTALL_DIR="${HOME}/mediamtx"
CONFIG_FILE="${INSTALL_DIR}/mediamtx.yml"
VERSION="${MEDIAMTX_VERSION:-v1.9.0}"
ARCHIVE="mediamtx_${VERSION#v}_linux_amd64.tar.gz"
URL="https://github.com/bluenviron/mediamtx/releases/download/${VERSION}/${ARCHIVE}"

mkdir -p "${INSTALL_DIR}"

if [[ ! -x "${INSTALL_DIR}/mediamtx" ]]; then
  echo "[INFO] Downloading MediaMTX ${VERSION}"
  tmp_dir="$(mktemp -d)"
  trap 'rm -rf "${tmp_dir}"' EXIT
  curl -L "${URL}" -o "${tmp_dir}/${ARCHIVE}"
  tar -xzf "${tmp_dir}/${ARCHIVE}" -C "${INSTALL_DIR}"
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "[WARN] ffmpeg is not installed in WSL."
  echo "       Install it with: sudo apt-get update && sudo apt-get install -y ffmpeg"
fi

ENV_FILE="${PROJECT_DIR}/.env"
read_env_value() {
  local key="$1"
  local value=""
  if [[ -f "${ENV_FILE}" ]]; then
    value="$(grep -E "^${key}=" "${ENV_FILE}" | tail -n 1 | cut -d= -f2- || true)"
    value="${value%\"}"
    value="${value#\"}"
    value="${value%\'}"
    value="${value#\'}"
  fi
  printf "%s" "${value}"
}

if [[ -f "${ENV_FILE}" ]]; then
  CAMERA1_SOURCE="${CAMERA1_SOURCE:-$(read_env_value CAMERA1_SOURCE)}"
  CAMERA2_SOURCE="${CAMERA2_SOURCE:-$(read_env_value CAMERA2_SOURCE)}"
fi

if [[ "${USE_SIMULATOR_CONFIG}" -eq 1 ]]; then
  CAMERA1_SOURCE="publisher"
  CAMERA2_SOURCE="${CAMERA2_SOURCE:-publisher}"
else
  CAMERA1_SOURCE="${CAMERA1_SOURCE:-rtsp://admin:password@192.168.1.100:554/stream1}"
  CAMERA2_SOURCE="${CAMERA2_SOURCE:-rtsp://admin:password@192.168.1.101:554/stream1}"
fi

export PROJECT_DIR CAMERA1_SOURCE CAMERA2_SOURCE

if [[ "${START_SIMULATOR}" -eq 0 ]]; then
python3 - <<'PY'
import os
import json
from pathlib import Path

project_dir = Path(os.environ["PROJECT_DIR"])
template = project_dir / "wsl" / "mediamtx.yml"
text = template.read_text()
for key in ("CAMERA1_SOURCE", "CAMERA2_SOURCE"):
    text = text.replace("${" + key + "}", json.dumps(os.environ[key]))
config_file = Path.home() / "mediamtx" / "mediamtx.yml"
config_file.write_text(text)
PY
fi

if [[ "${START_SIMULATOR}" -eq 1 ]]; then
  if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "[ERROR] Simulator mode requires ffmpeg in WSL."
    exit 1
  fi

  pkill -f "ffmpeg.*rtsp://localhost:8554/camera1" 2>/dev/null || true
  nohup ffmpeg \
    -re \
    -f lavfi \
    -i testsrc=size=1280x720:rate=30 \
    -f lavfi \
    -i sine=frequency=1000:sample_rate=44100 \
    -shortest \
    -c:v libx264 \
    -preset ultrafast \
    -tune zerolatency \
    -pix_fmt yuv420p \
    -c:a aac \
    -f rtsp \
    -rtsp_transport tcp \
    rtsp://localhost:8554/camera1 > "${INSTALL_DIR}/simulator.log" 2>&1 &
fi

echo "[OK] MediaMTX installed at ${INSTALL_DIR}/mediamtx"
if [[ "${START_SIMULATOR}" -eq 0 ]]; then
  echo "[OK] Config ready at ${CONFIG_FILE}"
fi
