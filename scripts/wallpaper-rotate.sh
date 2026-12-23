#!/bin/sh
# One-shot wallpaper rotator replacing variety (0 MiB idle RAM).
set -eu

# Skip cleanly if no X11 display is active yet (e.g. timer fired before login).
[ -n "${DISPLAY:-}" ] || exit 0

WALL_DIR="${WALL_DIR:-$HOME/.config/variety/Downloaded}"
if [ ! -d "$WALL_DIR" ]; then
    WALL_DIR="$HOME/Pictures/Wallpapers"
fi
[ -d "$WALL_DIR" ] || exit 0

PICK="$(find "$WALL_DIR" -type f \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.webp' \) | shuf -n 1)"
[ -n "$PICK" ] || exit 0

exec feh --bg-fill "$PICK"
