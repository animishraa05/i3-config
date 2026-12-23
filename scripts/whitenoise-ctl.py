#!/usr/bin/env python3
"""Control the gamma-wave mpv player over its JSON IPC socket.

Single source of truth for playback: mpv itself is queried for the real
state, so callers (i3 keybind, pomodoro timer) cannot desync it.

Environment overrides (used by the isolated test suite):
    WHITENOISE_SOCKET, WHITENOISE_PID_FILE, WHITENOISE_STATE_FILE,
    WHITENOISE_AUDIO
"""

import json
import os
import socket
import subprocess
import sys
import time

SOCKET = os.environ.get("WHITENOISE_SOCKET", "/tmp/mpv-whitenoise")
PID_FILE = os.environ.get("WHITENOISE_PID_FILE", "/tmp/mpv-whitenoise.pid")
STATE_FILE = os.environ.get("WHITENOISE_STATE_FILE", "/tmp/whitenoise.state")
AUDIO_FILE = os.environ.get(
    "WHITENOISE_AUDIO", os.path.expanduser("~/Music/gamma_waves.opus")
)


def alive(value):
    """Return True when the given pid is still running."""
    try:
        os.kill(value, 0)
    except OSError:
        return False
    return True


def pid():
    """Return the live mpv pid from the pid file, or None."""
    try:
        with open(PID_FILE) as f:
            value = int(f.read().strip())
    except (OSError, ValueError):
        return None
    return value if alive(value) else None


def request(command):
    """Send a JSON IPC command; return its response or None on failure."""
    if not os.path.exists(SOCKET):
        return None
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(2)
            conn.connect(SOCKET)
            conn.sendall(json.dumps({"command": command}).encode() + b"\n")
            data = b""
            while not data.endswith(b"\n"):
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data += chunk
        response = json.loads(data)
        return response if response.get("error") == "success" else None
    except (OSError, ValueError):
        return None


def status():
    """Report the player's real state: playing, paused, or stopped."""
    current = pid()
    if current is None:
        return "stopped"
    response = request(["get_property", "pause"])
    if response is None:
        return "stopped"
    return "paused" if response.get("data") else "playing"


def write_state(value):
    """Mirror the real state into STATE_FILE for other scripts."""
    try:
        if value == "stopped":
            os.remove(STATE_FILE)
        else:
            with open(STATE_FILE, "w") as f:
                f.write(value)
    except OSError:
        pass


def stop_player():
    """Quit mpv, then clean up its socket, pid and state files."""
    current = pid()
    if current is not None:
        request(["quit"])
        for _ in range(20):
            if not alive(current):
                break
            time.sleep(0.05)
        if alive(current):
            try:
                os.kill(current, 15)
            except OSError:
                pass
    for path in (SOCKET, PID_FILE, STATE_FILE):
        try:
            os.remove(path)
        except OSError:
            pass


def spawn():
    """Start the looping gamma-wave player and wait for its IPC socket."""
    stop_player()
    with open(os.devnull, "w") as devnull:
        process = subprocess.Popen(
            [
                "mpv",
                "--no-video",
                "--loop=inf",
                "--volume=65",
                "--input-ipc-server=" + SOCKET,
                "--really-quiet",
                AUDIO_FILE,
            ],
            stdin=subprocess.DEVNULL,
            stdout=devnull,
            stderr=devnull,
            start_new_session=True,
        )
    with open(PID_FILE, "w") as f:
        f.write(str(process.pid))
    for _ in range(50):
        if os.path.exists(SOCKET):
            break
        time.sleep(0.05)


def play():
    """Ensure gamma waves are playing: spawn or unpause as needed."""
    current = status()
    if current == "stopped":
        spawn()
    elif current == "paused":
        request(["set_property", "pause", False])
    write_state("playing")
    return "playing"


def pause():
    """Ensure gamma waves are paused (no-op when already stopped)."""
    current = status()
    if current == "playing":
        request(["set_property", "pause", True])
    value = "stopped" if current == "stopped" else "paused"
    write_state(value)
    return value


def toggle():
    """Toggle playback, spawning the player when it is not running."""
    current = status()
    if current == "playing":
        request(["set_property", "pause", True])
        write_state("paused")
    elif current == "paused":
        request(["set_property", "pause", False])
        write_state("playing")
    else:
        spawn()
        write_state("playing")
    return status()


def volume(delta):
    """Adjust mpv volume by a relative amount."""
    request(["add", "volume", delta])
    return status()


ACTIONS = {
    "play": play,
    "pause": pause,
    "stop": stop_player,
    "status": status,
    "toggle": toggle,
    "up": lambda: volume(5),
    "down": lambda: volume(-5),
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ACTIONS:
        print(
            "Usage: whitenoise-ctl.py [play|pause|stop|status|toggle|up|down]",
            file=sys.stderr,
        )
        sys.exit(1)
    result = ACTIONS[sys.argv[1]]()
    if result is not None:
        print(result)
