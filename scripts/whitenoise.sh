#!/bin/bash
# Gamma-wave toggle for i3 (mod+Shift+m).
# All IPC/state handling lives in whitenoise-ctl.py.
exec python3 "$HOME/.config/i3/scripts/whitenoise-ctl.py" toggle
