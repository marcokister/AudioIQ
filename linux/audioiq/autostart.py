"""Autostart über ~/.config/autostart/audioiq.desktop (Cinnamon: "Startprogramme")."""

import os
import shutil
import sys

DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "autostart")
PATH = os.path.join(DIR, "audioiq.desktop")


def _exec_line():
    if shutil.which("audioiq"):
        return "audioiq"
    # Aus dem Quellordner gestartet: genau diesen Aufruf wiederholen.
    main = os.path.abspath(sys.argv[0])
    return f'{sys.executable} "{main}"'


def enabled():
    try:
        with open(PATH, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return False
    # In "Startprogramme" ausgeschaltet: Hidden=true oder X-GNOME-Autostart-enabled=false
    lowered = text.lower()
    return "hidden=true" not in lowered and "x-gnome-autostart-enabled=false" not in lowered


def set_enabled(on):
    if not on:
        try:
            os.remove(PATH)
        except FileNotFoundError:
            pass
        return
    os.makedirs(DIR, exist_ok=True)
    with open(PATH, "w", encoding="utf-8") as f:
        f.write(
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=AudioIQ\n"
            "Comment=Audio-Ausgabe und -Eingabe mit einem Klick wechseln\n"
            f"Exec={_exec_line()}\n"
            "Icon=audioiq\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n"
            "X-GNOME-Autostart-Delay=2\n"
        )
