#!/usr/bin/env bash
# Copy this stack into another git repository. Existing files are never overwritten.
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
dst="$(cd "${1:?usage: ./install.sh /path/to/project}" && pwd)"
[ "$src" != "$dst" ] || { echo "Target is this repository"; exit 1; }
git -C "$dst" rev-parse --git-dir >/dev/null || { echo "Not a git repository: $dst"; exit 1; }
skipped=0
while IFS= read -r -d '' f; do
  case "$f" in README.md|install.sh|tests/*|docs/videos.md|docs/niches/*|.gitignore) continue;; esac
  if [ -e "$dst/$f" ]; then echo "kept yours: $f"; skipped=1; continue; fi
  mkdir -p "$dst/$(dirname "$f")"; cp -p "$src/$f" "$dst/$f"
done < <(git -C "$src" ls-files -z)
touch "$dst/.gitignore"
while IFS= read -r line; do
  grep -qxF -- "$line" "$dst/.gitignore" || printf '%s\n' "$line" >> "$dst/.gitignore"
done < "$src/.gitignore"
[ "$skipped" = 0 ] || echo "Merge the 'kept yours' files by hand from $src"
echo "Installed. Review with git status, then commit."
