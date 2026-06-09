#!/usr/bin/env bash
# Serve the local mirror at http://localhost:8000/
# Usage: ./serve.sh [port]
PORT="${1:-8000}"
cd "$(dirname "$0")/site" || exit 1
echo "Serving Dhilson Public School mirror at http://localhost:${PORT}/"
echo "Press Ctrl+C to stop."
exec python3 -m http.server "$PORT"
