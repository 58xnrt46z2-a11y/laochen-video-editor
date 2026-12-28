#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "${1:-}" = "--skill" ]; then
  target="$HOME/.agents/skills/laochen-video-editor"
  [ ! -e "$target" ] || { echo "Destination exists: $target" >&2; exit 1; }
  mkdir -p "$target"
  cp -R SKILL.md agents README.md LICENSE THIRD_PARTY_NOTICES.md scripts presets remotion examples tests package.json requirements.txt install.ps1 install.sh "$target/"
  cd "$target"
fi
for program in python3 node npm ffmpeg ffprobe; do
  command -v "$program" >/dev/null || { echo "Missing dependency: $program" >&2; exit 1; }
done
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm install --no-fund --no-audit --no-package-lock
.venv/bin/python scripts/edit.py --check
echo "Ready: $PWD"
