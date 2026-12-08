#!/bin/bash
# Start QGIS in background and stream logs
# Usage: ./scripts/docker-dev-logs.sh

set -e

PLUGIN_NAME="eCH_0271_plugin"
PLUGIN_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
QGIS_DATA_DIR="${HOME}/.local/share/QGIS"
CONTAINER_NAME="qgis_${PLUGIN_NAME}"

echo "🚀 Starting QGIS with live logs..."
echo "Plugin path: $PLUGIN_PATH"
echo "Data directory: $QGIS_DATA_DIR"
echo ""

# Ensure directories exist
mkdir -p "$QGIS_DATA_DIR"

# Allow X11 access
xhost +local:docker 2>/dev/null || xhost +local: 2>/dev/null || true

# Check if container already running
if docker ps --format "{{.Names}}" | grep -q "^${CONTAINER_NAME}$"; then
    echo "⚠️  Container already running. Stopping it first..."
    docker stop "$CONTAINER_NAME"
    sleep 2
fi

# Start QGIS in background
echo "📦 Starting container..."
docker run -d --rm \
    --name "$CONTAINER_NAME" \
    -v /tmp/.X11-unix:/tmp/.X11-unix:rw \
    -v "${HOME}/.Xauthority:${HOME}/.Xauthority:rw" \
    -v "$QGIS_DATA_DIR:/root/.local/share/QGIS" \
    -v "$PLUGIN_PATH:/root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/$PLUGIN_NAME" \
    -e DISPLAY="${DISPLAY}" \
    -e QT_X11_NO_MITSHM=1 \
    -e LIBGL_ALWAYS_SOFTWARE=1 \
    -e LANG=C.UTF-8 \
    -e LC_ALL=C.UTF-8 \
    -e QT_QPA_PLATFORM=xcb \
    qgis/qgis:3.44.0 qgis

echo "✅ Container started: $CONTAINER_NAME"
echo ""
echo "📋 Streaming logs (Ctrl+C to stop container and exit)..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Stream logs and handle interrupt
trap "echo ''; echo '🛑 Stopping container...'; docker stop '$CONTAINER_NAME' 2>/dev/null || true; exit 0" INT

# Follow logs
docker logs -f "$CONTAINER_NAME"
