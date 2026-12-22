"""PipeWire/PulseAudio über `pactl`: Geräte auflisten, Standardgeräte lesen/setzen, Änderungen beobachten.

Linux Mint nutzt PipeWire mit pipewire-pulse (ältere Versionen PulseAudio). Beide sprechen
dasselbe Protokoll, `pactl` funktioniert also mit beiden.

Änderungen kommen über `pactl subscribe` als Ereignis an (eine Zeile pro Ereignis).
AudioIQ wartet blockierend auf diese Zeilen, es fragt nichts regelmäßig ab: im Leerlauf 0 % CPU.
"""

import os
import subprocess
from dataclasses import dataclass

from gi.repository import GLib

# pactl-Ausgabe immer englisch, unabhängig von der Systemsprache.
_ENV = dict(os.environ, LC_ALL="C", LANG="C")


@dataclass(frozen=True)
class Device:
    uid: str   # interner Name, z. B. alsa_output.usb-…; bleibt beim Aus-/Einstecken gleich
    name: str  # Anzeigename (Description)


def _run(*args):
    try:
        out = subprocess.run(["pactl", *args], env=_ENV, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout if out.returncode == 0 else None


def parse_devices(text, skip_monitors):
    """Liest die Ausgabe von `pactl list sinks|sources` (LC_ALL=C)."""
    devices = []
    uid = desc = None
    monitor = False

    def flush():
        if uid and not (skip_monitors and monitor):
            devices.append(Device(uid, desc or uid))

    for raw in (text or "").splitlines():
        line = raw.strip()
        if raw.startswith(("Sink #", "Source #")):
            flush()
            uid = desc = None
            monitor = False
        elif line.startswith("Name: ") and uid is None:
            uid = line[6:].strip()
        elif line.startswith("Description: ") and desc is None:
            desc = line[13:].strip()
        elif line.startswith("Monitor of Sink: "):
            monitor = line[17:].strip() != "n/a"
    flush()
    return devices


def parse_defaults(text):
    """Liest Standard-Ausgabe und -Eingabe aus `pactl info` (LC_ALL=C)."""
    sink = source = None
    for line in (text or "").splitlines():
        if line.startswith("Default Sink: "):
            sink = line[14:].strip()
        elif line.startswith("Default Source: "):
            source = line[16:].strip()
    return sink, source


def outputs():
    return parse_devices(_run("list", "sinks"), skip_monitors=False)


def inputs():
    # "Monitor of …"-Quellen sind keine echten Mikrofone und werden ausgeblendet.
    return parse_devices(_run("list", "sources"), skip_monitors=True)


def defaults():
    return parse_defaults(_run("info"))


def set_default(uid, is_output):
    """Setzt das Standardgerät. Laufende Wiedergaben ohne festes Gerät folgen automatisch."""
    return _run("set-default-sink" if is_output else "set-default-source", uid) is not None


# Ereignisse, die die Geräteliste oder die Standardgeräte ändern können.
# "change" auf sink/source (z. B. Lautstärke) wird ignoriert, das wäre sehr häufig und bringt nichts.
def is_relevant(line):
    line = line.strip()
    if not line.startswith("Event '"):
        return False
    if " on server" in line:
        return True
    if line.startswith(("Event 'new' on ", "Event 'remove' on ")):
        return any(f" on {kind} #" in line for kind in ("sink", "source", "card"))
    if line.startswith("Event 'change' on card"):
        return True  # Profilwechsel (z. B. Bluetooth A2DP/Headset)
    return False


class Watcher:
    """Startet `pactl subscribe` und ruft `on_change` (gebündelt) auf, wenn sich etwas tut.

    Der Prozess schläft, bis der Audioserver etwas meldet. Stirbt er (z. B. Neustart von
    PipeWire), wird er nach einer kurzen Pause neu gestartet; die Pausen werden länger,
    falls er sofort wieder endet.
    """

    DEBOUNCE_MS = 200

    def __init__(self, on_change):
        self._on_change = on_change
        self._proc = None
        self._watch = None
        self._pending = None
        self._retry_s = 1
        self._buf = b""
        self._start()

    def _start(self):
        try:
            self._proc = subprocess.Popen(["pactl", "subscribe"], env=_ENV, stdout=subprocess.PIPE,
                                          stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        except OSError:
            self._schedule_restart()
            return False
        os.set_blocking(self._proc.stdout.fileno(), False)
        self._watch = GLib.io_add_watch(self._proc.stdout.fileno(), GLib.PRIORITY_DEFAULT,
                                        GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, self._on_io)
        # Nach (Neu-)Start einmal abgleichen: in der Zwischenzeit kann sich etwas geändert haben.
        self._trigger()
        return False

    def _on_io(self, _fd, cond):
        data = b""
        if cond & GLib.IO_IN:
            try:
                data = os.read(self._proc.stdout.fileno(), 65536)
            except BlockingIOError:
                return True
            except OSError:
                data = b""
        if data:
            self._buf += data
            *lines, self._buf = self._buf.split(b"\n")
            if any(is_relevant(l.decode("utf-8", "replace")) for l in lines):
                self._retry_s = 1
                self._trigger()
            return True
        # EOF: pactl beendet
        self._watch = None
        try:
            self._proc.kill()
            self._proc.wait(timeout=1)
        except Exception:
            pass
        self._proc = None
        self._buf = b""
        self._schedule_restart()
        return False

    def _schedule_restart(self):
        GLib.timeout_add_seconds(self._retry_s, self._start)
        self._retry_s = min(self._retry_s * 2, 60)

    def _trigger(self):
        if self._pending is None:
            self._pending = GLib.timeout_add(self.DEBOUNCE_MS, self._fire)

    def _fire(self):
        self._pending = None
        self._on_change()
        return False

    def stop(self):
        if self._watch:
            GLib.source_remove(self._watch)
            self._watch = None
        if self._proc:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            self._proc = None
