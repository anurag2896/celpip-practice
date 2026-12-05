#!/bin/bash
# One-time setup for the CELPIP practice app.
# Creates a private Python 3.12 environment inside this folder and downloads
# the free offline speech-to-text model (Whisper "small.en", about 480 MB).
# Nothing is installed system-wide.
set -e
cd "$(dirname "$0")"
HERE="$(pwd)"

echo "== CELPIP practice: one-time setup =="

# 1. A small helper environment that holds "uv" (a Python installer).
if [ ! -x .tools/bin/uv ]; then
  echo "-> Installing the uv helper (local to this folder)"
  /usr/bin/env python3 -m venv .tools
  .tools/bin/pip install -q --disable-pip-version-check uv
fi

# 2. Python 3.12 + faster-whisper, kept inside this folder.
export UV_PYTHON_INSTALL_DIR="$HERE/.tools/python"
if [ ! -x .venv/bin/python ]; then
  echo "-> Creating the app's Python 3.12 environment"
  .tools/bin/uv venv -q --python 3.12 .venv
fi
echo "-> Installing faster-whisper (speech-to-text)"
.tools/bin/uv pip install -q --python .venv/bin/python faster-whisper

# 3. Download the transcription model once, so transcription works offline later.
echo "-> Downloading the Whisper model (first time only, ~480 MB)"
.venv/bin/python transcribe.py --download-model

echo "== Setup finished =="
