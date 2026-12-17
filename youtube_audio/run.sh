#!/bin/sh
echo "Updating yt-dlp..."
pip install --no-cache-dir -q -U "yt-dlp[default]" || echo "yt-dlp update failed, using the installed version"
yt-dlp --version
exec python3 -u /app/server.py
