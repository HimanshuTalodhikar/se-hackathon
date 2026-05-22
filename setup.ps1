#Requires -RunAsAdministrator
[CmdletBinding()]
param(
    [switch]$UseSimulator,
    [switch]$SkipDocker,
    [string]$FirewallRuleName = "Docker-WSL-Camera"
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "`n=== $Message ===" -ForegroundColor Cyan
}

function Require-Command {
    param([string]$Command)
    if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) {
        throw "Required command '$Command' was not found."
    }
}

Write-Step "Docker-WSL Camera Bridge Setup"
Require-Command docker
Require-Command wsl

Write-Step "Discovering network values"
$wslIp = (wsl hostname -I).Trim().Split(" ", [System.StringSplitOptions]::RemoveEmptyEntries)[0]
Write-Host "WSL IP: $wslIp" -ForegroundColor Green

$dockerGateway = docker network inspect bridge --format "{{range .IPAM.Config}}{{.Gateway}}{{end}}"
if (-not $dockerGateway) {
    throw "Could not discover Docker bridge gateway. Is Docker Desktop running?"
}

$gatewayParts = $dockerGateway.Split(".")
$dockerSubnet = "$($gatewayParts[0]).$($gatewayParts[1]).0.0/16"
Write-Host "Docker gateway: $dockerGateway" -ForegroundColor Green
Write-Host "Docker subnet:  $dockerSubnet" -ForegroundColor Green

Write-Step "Configuring Windows Firewall"
Remove-NetFirewallRule -DisplayName $FirewallRuleName -ErrorAction SilentlyContinue
New-NetFirewallRule `
    -DisplayName $FirewallRuleName `
    -Direction Inbound `
    -Protocol TCP `
    -LocalPort 554,8554,8080,8888,8889,9997 `
    -RemoteAddress $dockerSubnet `
    -Action Allow `
    -Profile Any | Out-Null
Write-Host "Firewall rule '$FirewallRuleName' created." -ForegroundColor Green

Write-Step "Starting MediaMTX in WSL"
$repoPath = (Get-Location).Path -replace "\\", "/"
$wslRepoPath = (wsl wslpath -a "$repoPath").Trim()

wsl bash -lc "cd '$wslRepoPath' && ./wsl/install_mediamtx.sh $(if ($UseSimulator) { '--simulator-config' })"

wsl bash -lc "pkill mediamtx 2>/dev/null || true; nohup ~/mediamtx/mediamtx ~/mediamtx/mediamtx.yml > ~/mediamtx/mediamtx.log 2>&1 &"
Start-Sleep -Seconds 2

if ($UseSimulator) {
    wsl bash -lc "cd '$wslRepoPath' && ./wsl/install_mediamtx.sh --start-simulator"
    Start-Sleep -Seconds 2
}

$apiResponse = wsl bash -lc "curl -fsS http://localhost:9997/v3/paths/list 2>/dev/null || true"
if ($apiResponse) {
    Write-Host "MediaMTX API is responding." -ForegroundColor Green
} else {
    Write-Host "WARNING: MediaMTX API did not respond. Check WSL log: ~/mediamtx/mediamtx.log" -ForegroundColor Yellow
}

if (-not $SkipDocker) {
    Write-Step "Building and starting Docker containers"
    docker compose up --build -d
    Write-Host "Docker containers started." -ForegroundColor Green
}

Write-Step "Setup Complete"
Write-Host "Container RTSP URL: rtsp://host.docker.internal:8554/camera1" -ForegroundColor Green
Write-Host "Logs: docker compose logs -f" -ForegroundColor Green
