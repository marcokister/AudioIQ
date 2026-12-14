"""Zustand für die Oberfläche: Gerätelisten, aktuelle Standardgeräte, Save/Reset."""

import locale
import os

from . import audio

DEMO = bool(os.environ.get("AUDIOIQ_DEMO"))

_DEMO_OUT = [
    audio.Device("d1", "Eingebaute Lautsprecher"),
    audio.Device("d2", "Bluetooth-Kopfhörer"),
    audio.Device("d3", "HDMI-Monitor"),
    audio.Device("d4", "USB Audio Interface"),
]
_DEMO_IN = [
    audio.Device("d5", "Eingebautes Mikrofon"),
    audio.Device("d2", "Bluetooth-Kopfhörer"),
    audio.Device("d4", "USB Audio Interface"),
    audio.Device("d6", "USB Podcast-Mikrofon"),
]


def _sort(devices):
    return sorted(devices, key=lambda d: locale.strxfrm(d.name.casefold()))


class AudioModel:
    def __init__(self, settings):
        self._settings = settings
        self.outputs = []
        self.inputs = []
        self.current_output = None  # uid
        self.current_input = None
        self.saved_output = None if DEMO else self._load("Output")  # {"uid":…, "name":…}
        self.saved_input = None if DEMO else self._load("Input")
        self._known = None
        # Der Nutzer hat über AudioIQ ein anderes Gerät gewählt, als mit Save gemerkt ist.
        self._deviated = False
        self._listeners = []
        self._demo_out, self._demo_in = "d4", "d6"
        self._watcher = None
        self.refresh()
        if not DEMO:
            self._restore(only_new=None)  # beim Start: gemerkte Geräte setzen, falls vorhanden
            self._watcher = audio.Watcher(self.refresh)

    def add_listener(self, fn):
        self._listeners.append(fn)

    def _notify(self):
        for fn in self._listeners:
            fn()

    def refresh(self):
        if DEMO:
            self.outputs, self.inputs = _sort(_DEMO_OUT), _sort(_DEMO_IN)
            self.current_output, self.current_input = self._demo_out, self._demo_in
            self._notify()
            return
        self.outputs = _sort(audio.outputs())
        self.inputs = _sort(audio.inputs())
        self.current_output, self.current_input = audio.defaults()

        uids = {"o:" + d.uid for d in self.outputs} | {"i:" + d.uid for d in self.inputs}
        if self._known is not None:
            appeared = uids - self._known
            self._known = uids
            if appeared and self._restore(only_new=appeared):
                self.current_output, self.current_input = audio.defaults()
        else:
            self._known = uids
        self._notify()

    def select(self, device, is_output):
        if DEMO:
            if is_output:
                self._demo_out = device.uid
            else:
                self._demo_in = device.uid
        else:
            audio.set_default(device.uid, is_output)
        self._deviated = self.has_saved
        self.refresh()

    @property
    def differs_from_saved(self):
        return bool((self.saved_output and self.saved_output["uid"] != self.current_output)
                    or (self.saved_input and self.saved_input["uid"] != self.current_input))

    @property
    def needs_set(self):
        """Der "Set"-Button erscheint, wenn der Nutzer über AudioIQ vom gemerkten Profil abgewichen ist."""
        return self._deviated and self.differs_from_saved

    def apply_saved(self):
        """Versucht, die mit Save gemerkten Geräte wieder einzustellen ("Set")."""
        if DEMO:
            if self.saved_output:
                self._demo_out = self.saved_output["uid"]
            if self.saved_input:
                self._demo_in = self.saved_input["uid"]
        else:
            self._restore(only_new=None)
        self.refresh()
        # Fehlt ein gemerktes Gerät gerade, bleibt der Button sichtbar.
        self._deviated = self.differs_from_saved
        self._notify()

    # Save / Reset

    def save_current(self):
        out = next((d for d in self.outputs if d.uid == self.current_output), None)
        inp = next((d for d in self.inputs if d.uid == self.current_input), None)
        if out:
            self.saved_output = {"uid": out.uid, "name": out.name}
        if inp:
            self.saved_input = {"uid": inp.uid, "name": inp.name}
        if not DEMO:
            self._settings.set("savedOutput", self.saved_output)
            self._settings.set("savedInput", self.saved_input)
        self._deviated = False
        self._notify()

    def reset_saved(self):
        self.saved_output = self.saved_input = None
        if not DEMO:
            self._settings.set("savedOutput", None)
            self._settings.set("savedInput", None)
        self._deviated = False
        self._notify()

    @property
    def has_saved(self):
        return bool(self.saved_output or self.saved_input)

    def _restore(self, only_new):
        """Setzt gemerkte Geräte, wenn sie vorhanden sind. Mit `only_new` nur für Geräte, die gerade
        neu aufgetaucht sind (eine spätere Handauswahl bleibt sonst unangetastet)."""
        changed = False
        for saved, devices, current, prefix, is_out in (
            (self.saved_output, self.outputs, self.current_output, "o:", True),
            (self.saved_input, self.inputs, self.current_input, "i:", False),
        ):
            if not saved or (only_new is not None and prefix + saved["uid"] not in only_new):
                continue
            if saved["uid"] != current and any(d.uid == saved["uid"] for d in devices):
                changed = audio.set_default(saved["uid"], is_out) or changed
        return changed

    def _load(self, kind):
        v = self._settings.get("saved" + kind)
        return v if isinstance(v, dict) and v.get("uid") else None

    def name_of(self, uid, devices):
        return next((d.name for d in devices if d.uid == uid), "–")
