#!/usr/bin/env bash
# Installs the free toolchain into studio/.venv and the voice model into ~/.cache/studio. Needs uv and ffmpeg.
set -euo pipefail
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "Install ffmpeg first"; exit 1; }
command -v uv >/dev/null || { echo "Install uv first: https://docs.astral.sh/uv/"; exit 1; }
[ -d .venv ] || uv venv -q -p 3.13 .venv
uv pip install -q -p .venv/bin/python bpy==5.3.1 kokoro-onnx==0.7.0 soundfile numpy
models="${STUDIO_MODELS:-$HOME/.cache/studio}"
mkdir -p "$models"
for f in kokoro-v1.0.int8.onnx voices-v1.0.bin; do
  [ -s "$models/$f" ] || { curl -fL --retry 3 -o "$models/$f.part" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f" && mv "$models/$f.part" "$models/$f"; }
done
fc-list | grep -q "Inter" || echo "Note: install the Inter font, or captions fall back to another typeface"
echo "Ready"
