#!/bin/sh
# Prohori: run on this computer (macOS / Linux). Double-click or run: sh start-prohori.sh
cd "$(dirname "$0")"
URL="http://localhost:8000/#home"
( sleep 1; (command -v open >/dev/null && open "$URL") || (command -v xdg-open >/dev/null && xdg-open "$URL") ) &
python3 ../backend/server.py --port 8000
