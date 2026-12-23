#!/bin/sh
# On-demand Bluetooth launcher (0 MiB idle applet RAM).
set -eu

if ! systemctl is-active --quiet bluetooth.service; then
    pkexec systemctl start bluetooth.service || exit 1
fi

exec blueman-manager
