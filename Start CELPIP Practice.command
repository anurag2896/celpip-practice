#!/bin/bash
# Double-click this file to start the CELPIP practice app.
# The first run sets things up (a few minutes, needs internet once). After that it starts in seconds.
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ] || [ ! -d models ]; then
  ./setup.sh || { echo; echo "Setup failed - see the messages above."; read -p "Press Enter to close."; exit 1; }
fi
echo
echo "Starting... your browser will open in a moment."
echo "Keep this window open while you practise. Close it when you are done."
echo
.venv/bin/python server.py --open
