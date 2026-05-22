# Docker to WSL Camera Bridge

This project implements the Docker/WSL IP camera connectivity solution described in `Docker_WSL_Camera_SRS.docx`.

Containers read camera streams through:

```text
rtsp://host.docker.internal:8554/{camera-name}
```

MediaMTX runs inside WSL and relays physical camera streams, while Docker containers connect through the Windows host gateway. This avoids hardcoding WSL's dynamic IP address.

## Files

```text
.
├── setup.ps1
├── docker-compose.yml
├── Dockerfile
├── stream_reader.py
├── .env.example
├── wsl/
│   ├── install_mediamtx.sh
│   └── mediamtx.yml
└── tests/
    ├── test_connectivity.sh
    └── test_stream.py
```

## Quick Start

1. Copy the environment template:

```powershell
Copy-Item .env.example .env
```

2. Edit `.env` and replace camera URLs with your camera RTSP URLs.

3. Install MediaMTX inside WSL:

```powershell
wsl bash ./wsl/install_mediamtx.sh
```

4. Run setup from an Administrator PowerShell:

```powershell
.\setup.ps1
```

5. Watch logs:

```powershell
docker compose logs -f
```

## Simulator Mode

If you do not have a physical camera yet, run:

```powershell
.\setup.ps1 -UseSimulator
```

This starts a generated FFmpeg test stream in WSL and publishes it through MediaMTX as `camera1`.

## Manual Validation

```powershell
docker run --rm --add-host=host.docker.internal:host-gateway linuxserver/ffmpeg `
  -rtsp_transport tcp `
  -i rtsp://host.docker.internal:8554/camera1 `
  -t 5 -f null -
```

The container application is healthy when it logs frame counts such as:

```text
[FRAME] #30 size=1920x1080
```

## Security Notes

- Keep camera credentials in `.env`, never in `Dockerfile` or committed source.
- The Windows firewall rule is scoped to the Docker subnet.
- Do not expose MediaMTX API port `9997` to public networks.
- Prefer RTSP over TCP for reliability.
