"""Einstellungen als JSON in ~/.config/audioiq/settings.json."""

import json
import os

CONFIG_DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "audioiq")
PATH = os.path.join(CONFIG_DIR, "settings.json")


class Settings:
    def __init__(self, path=PATH):
        self._path = path
        try:
            with open(path, encoding="utf-8") as f:
                self._data = json.load(f)
            if not isinstance(self._data, dict):
                self._data = {}
        except (OSError, ValueError):
            self._data = {}

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        if value is None:
            self._data.pop(key, None)
        else:
            self._data[key] = value
        self._write()

    def _write(self):
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        tmp = self._path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, self._path)
