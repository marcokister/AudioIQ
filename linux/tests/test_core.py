"""Tests ohne Bildschirm und ohne Audioserver: python3 -m unittest discover -s tests"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from audioiq import audio  # noqa: E402
from audioiq.placement import PlacementStore, placement_for, point_for  # noqa: E402
from audioiq.settings import Settings  # noqa: E402

SINKS = """Sink #0
\tState: SUSPENDED
\tName: alsa_output.pci-0000_00_1f.3.analog-stereo
\tDescription: Built-in Audio Analog Stereo
\tProperties:
\t\tdevice.description = "Built-in Audio Analog Stereo"
Sink #57
\tName: bluez_output.AA_BB.1
\tDescription: WH-1000XM4
"""

SOURCES = """Source #1
\tName: alsa_output.pci-0000_00_1f.3.analog-stereo.monitor
\tDescription: Monitor of Built-in Audio Analog Stereo
\tMonitor of Sink: alsa_output.pci-0000_00_1f.3.analog-stereo
Source #2
\tName: alsa_input.usb-Rode_NT-USB.mono-fallback
\tDescription: NT-USB Mono
\tMonitor of Sink: n/a
"""

INFO = """Server String: /run/user/1000/pulse/native
Server Name: PulseAudio (on PipeWire 1.0.5)
Default Sink: bluez_output.AA_BB.1
Default Source: alsa_input.usb-Rode_NT-USB.mono-fallback
"""


class ParseTests(unittest.TestCase):
    def test_sinks(self):
        d = audio.parse_devices(SINKS, skip_monitors=False)
        self.assertEqual([x.name for x in d], ["Built-in Audio Analog Stereo", "WH-1000XM4"])
        self.assertEqual(d[1].uid, "bluez_output.AA_BB.1")

    def test_sources_skip_monitors(self):
        d = audio.parse_devices(SOURCES, skip_monitors=True)
        self.assertEqual([x.uid for x in d], ["alsa_input.usb-Rode_NT-USB.mono-fallback"])

    def test_defaults(self):
        self.assertEqual(audio.parse_defaults(INFO),
                         ("bluez_output.AA_BB.1", "alsa_input.usb-Rode_NT-USB.mono-fallback"))
        self.assertEqual(audio.parse_defaults(""), (None, None))

    def test_events(self):
        self.assertTrue(audio.is_relevant("Event 'new' on sink #58"))
        self.assertTrue(audio.is_relevant("Event 'remove' on source #3"))
        self.assertTrue(audio.is_relevant("Event 'change' on server #-1"))
        self.assertTrue(audio.is_relevant("Event 'change' on card #45"))
        self.assertFalse(audio.is_relevant("Event 'change' on sink #58"))  # Lautstärke
        self.assertFalse(audio.is_relevant("Event 'new' on sink-input #120"))
        self.assertFalse(audio.is_relevant("Event 'change' on source-output #9"))


LAPTOP = ("eDP-1", (0, 0, 1920, 1080), (0, 0, 1920, 1040))
EXTERNAL = ("HDMI-1", (1920, 0, 2560, 1440), (1920, 0, 2560, 1400))


class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.settings = Settings(os.path.join(self.tmp.name, "s.json"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_roundtrip(self):
        area = (0, 0, 1920, 1040)
        for x, y in ((10, 10), (1860, 20), (30, 990), (1800, 900)):
            p = placement_for(x, y, area, "x", 40)
            self.assertEqual(point_for(p, area, 40), (x, y))

    def test_keeps_corner_on_resolution_change(self):
        p = placement_for(1860, 20, (0, 0, 1920, 1040), "x", 40)  # 20 px vom rechten Rand
        self.assertEqual(point_for(p, (0, 0, 1280, 760), 40), (1220, 20))

    def test_monitor_off_and_back(self):
        store = PlacementStore(self.settings, 40)
        store.remember(4400, 30, [LAPTOP, EXTERNAL])  # rechts oben am externen Monitor
        # Monitor aus: gleiche Ecke auf dem Laptop
        self.assertEqual(store.resolve([LAPTOP]), (1920 - 40 - 40, 30))
        # Monitor wieder da: zurück an die alte Stelle
        self.assertEqual(store.resolve([LAPTOP, EXTERNAL]), (4400, 30))

    def test_persisted(self):
        store = PlacementStore(self.settings, 40)
        store.remember(100, 200, [LAPTOP])
        again = PlacementStore(Settings(os.path.join(self.tmp.name, "s.json")), 40)
        self.assertEqual(again.resolve([LAPTOP]), (100, 200))

    def test_empty(self):
        self.assertIsNone(PlacementStore(self.settings, 40).resolve([LAPTOP]))


class SetButtonTests(unittest.TestCase):
    """Set erscheint, wenn der Nutzer über AudioIQ vom gemerkten Profil abweicht."""

    def setUp(self):
        from unittest import mock
        from audioiq import model as model_mod
        self.tmp = tempfile.TemporaryDirectory()
        self.state = {"out": "speakers", "in": "mic"}
        outs = [audio.Device("speakers", "Lautsprecher"), audio.Device("hdmi", "HDMI")]
        ins = [audio.Device("mic", "Mikrofon"), audio.Device("usb", "USB-Mikrofon")]

        def set_default(uid, is_output):
            self.state["out" if is_output else "in"] = uid
            return True

        self.patches = [
            mock.patch.object(model_mod.audio, "outputs", lambda: outs),
            mock.patch.object(model_mod.audio, "inputs", lambda: ins),
            mock.patch.object(model_mod.audio, "defaults", lambda: (self.state["out"], self.state["in"])),
            mock.patch.object(model_mod.audio, "set_default", set_default),
            mock.patch.object(model_mod.audio, "Watcher", lambda cb: None),
        ]
        for p in self.patches:
            p.start()
        self.model = model_mod.AudioModel(Settings(os.path.join(self.tmp.name, "s.json")))
        self.outs, self.ins = outs, ins

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_no_set_without_saved_profile(self):
        self.model.select(self.outs[1], True)
        self.assertFalse(self.model.needs_set)

    def test_set_after_change_and_apply(self):
        self.model.save_current()
        self.assertFalse(self.model.needs_set)
        self.model.select(self.outs[1], True)
        self.model.select(self.ins[1], False)
        self.assertTrue(self.model.needs_set)
        self.model.apply_saved()
        self.assertEqual((self.state["out"], self.state["in"]), ("speakers", "mic"))
        self.assertFalse(self.model.needs_set)

    def test_selecting_saved_device_again_hides_set(self):
        self.model.save_current()
        self.model.select(self.outs[1], True)
        self.assertTrue(self.model.needs_set)
        self.model.select(self.outs[0], True)
        self.assertFalse(self.model.needs_set)

    def test_save_and_reset_hide_set(self):
        self.model.save_current()
        self.model.select(self.outs[1], True)
        self.model.save_current()
        self.assertFalse(self.model.needs_set)
        self.model.select(self.outs[0], True)
        self.model.reset_saved()
        self.assertFalse(self.model.needs_set)

    def test_change_outside_audioiq_shows_no_set(self):
        self.model.save_current()
        self.state["out"] = "hdmi"  # z. B. in den Systemeinstellungen umgestellt
        self.model.refresh()
        self.assertFalse(self.model.needs_set)


if __name__ == "__main__":
    unittest.main()
