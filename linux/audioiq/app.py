"""AudioIQ für Linux: schwebender Punkt, Auswahlfenster und Tray-Symbol."""

import os
import signal

# Unter Wayland über XWayland laufen: nur so darf ein Fenster seine Position selbst
# bestimmen und "immer im Vordergrund" bleiben. Muss vor dem Laden von GTK passieren.
os.environ.setdefault("GDK_BACKEND", "x11")

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk  # noqa: E402

from . import __version__, autostart, dot  # noqa: E402
from .model import AudioModel  # noqa: E402
from .placement import PlacementStore, clamp  # noqa: E402
from .settings import Settings  # noqa: E402

APP_ID = "de.marcokister.AudioIQ"
WEBSITE = "https://www.marcokister.de/AudioIQ/"
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
ICON = os.path.join(DATA_DIR, "icons", "256.png")
TRAY_ICON = os.path.join(DATA_DIR, "icons", "48.png")

DOT = 40
PAD = 8
HEADER = DOT + 2 * PAD
PANEL_WIDTH = 260
MIN_OPACITY = 0.25
DRAG_THRESHOLD = 3

CSS = b"""
window.aiq-floating { background-color: transparent; }
.aiq-panel {
    background-color: @theme_bg_color;
    border: 1px solid alpha(@theme_fg_color, 0.18);
    border-radius: 12px;
}
.aiq-title { font-weight: bold; font-size: 14px; }
.aiq-section { font-size: 10px; font-weight: bold; opacity: 0.6; }
.aiq-small { font-size: 10px; opacity: 0.65; }
.aiq-row {
    padding: 3px 6px; min-height: 0; border-radius: 5px;
    border: none; box-shadow: none; background: none;
}
.aiq-row:hover { background-color: alpha(@theme_fg_color, 0.10); }
.aiq-row.selected { background-color: alpha(@theme_selected_bg_color, 0.22); }
.aiq-row.selected label { font-weight: bold; }
.aiq-button { padding: 1px 10px; min-height: 0; font-size: 12px; }
"""


# ---------------------------------------------------------------------------
# Bildschirme

def monitors():
    """Liste von (id, geometry, workarea); der Hauptbildschirm zuerst."""
    display = Gdk.Display.get_default()
    result = []
    primary = display.get_primary_monitor()
    for i in range(display.get_n_monitors()):
        m = display.get_monitor(i)
        g, w = m.get_geometry(), m.get_workarea()
        # Unter X11 liefert get_model() den Anschluss (z. B. "HDMI-1"), der beim Aus- und
        # Einschalten gleich bleibt. Hersteller dazu, damit getauschte Monitore unterscheidbar sind.
        ident = "|".join(x for x in (m.get_manufacturer(), m.get_model()) if x) or f"{g.x},{g.y},{g.width}x{g.height}"
        entry = (ident, (g.x, g.y, g.width, g.height), (w.x, w.y, w.width, w.height))
        if m == primary:
            result.insert(0, entry)
        else:
            result.append(entry)
    return result


# ---------------------------------------------------------------------------
# Fenster

class FloatingWindow(Gtk.Window):
    """Rahmenlos, über allen Fenstern, auf allen Arbeitsflächen, nicht in der Fensterliste."""

    def __init__(self, application, accept_focus):
        super().__init__(type=Gtk.WindowType.TOPLEVEL, application=application, title="AudioIQ")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_keep_above(True)
        self.stick()
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.UTILITY)
        self.set_accept_focus(accept_focus)
        self.set_focus_on_map(accept_focus)
        self.set_app_paintable(True)
        self.get_style_context().add_class("aiq-floating")
        visual = self.get_screen().get_rgba_visual()
        if visual:
            self.set_visual(visual)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK)
        self._drag = None
        self.target = None  # gewünschte Position, wird nach dem Anzeigen erneut gesetzt
        self.connect("map-event", self._on_map)

    def place(self, x, y):
        self.target = (x, y)
        self.move(x, y)

    def _on_map(self, *_):
        if self.target:
            self.move(*self.target)
        self.set_keep_above(True)
        self.stick()

    # Klick und Ziehen unterscheiden: bewegt sich die Maus mehr als ein paar Pixel,
    # wird das Fenster verschoben, sonst ist es ein Klick.
    def start_drag(self, event):
        wx, wy = self.get_position()
        self._drag = (event.x_root, event.y_root, wx, wy, False)

    def update_drag(self, event):
        if not self._drag:
            return
        sx, sy, wx, wy, moving = self._drag
        dx, dy = event.x_root - sx, event.y_root - sy
        if not moving and (dx * dx + dy * dy) > DRAG_THRESHOLD ** 2:
            moving = True
            self._drag = (sx, sy, wx, wy, True)
        if moving:
            self.move(int(wx + dx), int(wy + dy))

    def end_drag(self):
        """Gibt True zurück, wenn verschoben wurde, False bei einem Klick, None ohne Ziehen."""
        if not self._drag:
            return None
        moved = self._drag[4]
        self._drag = None
        return moved


class DotWindow(FloatingWindow):
    def __init__(self, application, on_click, on_moved, on_menu):
        super().__init__(application, accept_focus=False)
        self.on_click, self.on_moved, self.on_menu = on_click, on_moved, on_menu
        self.set_default_size(DOT, DOT)
        area = Gtk.DrawingArea()
        area.set_size_request(DOT, DOT)
        area.connect("draw", lambda _w, cr: dot.draw(cr, DOT))
        self.add(area)
        self.set_tooltip_text("AudioIQ – klicken zum Öffnen, ziehen zum Verschieben")
        self.connect("button-press-event", self._press)
        self.connect("motion-notify-event", lambda _w, e: self.update_drag(e))
        self.connect("button-release-event", self._release)
        self.connect("realize", self._shape)

    def _shape(self, *_):
        # Nur der runde Bereich nimmt Klicks an; ohne Compositor auch nur dieser sichtbar.
        import cairo
        surface = cairo.ImageSurface(cairo.FORMAT_A1, DOT, DOT)
        cr = cairo.Context(surface)
        cr.arc(DOT / 2, DOT / 2, DOT / 2, 0, 6.2832)
        cr.fill()
        region = Gdk.cairo_region_create_from_surface(surface)
        self.input_shape_combine_region(region)
        if not self.get_screen().is_composited():
            self.shape_combine_region(region)

    def _press(self, _w, event):
        if event.type != Gdk.EventType.BUTTON_PRESS:
            return True
        if event.button == 3 or (event.button == 1 and event.state & Gdk.ModifierType.CONTROL_MASK):
            self.on_menu(event)
        elif event.button == 1:
            self.start_drag(event)
        return True

    def _release(self, _w, event):
        if event.button != 1:
            return True
        moved = self.end_drag()
        if moved:
            self.on_moved()
        elif moved is False:
            self.on_click()
        return True


class PanelWindow(FloatingWindow):
    def __init__(self, application, model, settings, on_collapse, on_moved):
        super().__init__(application, accept_focus=True)
        self.model, self.settings = model, settings
        self.on_collapse, self.on_moved = on_collapse, on_moved

        frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        frame.get_style_context().add_class("aiq-panel")
        frame.set_size_request(PANEL_WIDTH, -1)
        self.add(frame)

        # Kopfzeile: Punkt (klicken = zuklappen) und Titel; Ziehen verschiebt das Fenster.
        header = Gtk.Box(spacing=8)
        header.set_size_request(-1, HEADER)
        header.set_margin_start(PAD)
        header.set_margin_end(PAD)
        hdot = Gtk.DrawingArea()
        hdot.set_size_request(DOT, DOT)
        hdot.set_valign(Gtk.Align.CENTER)
        hdot.connect("draw", lambda _w, cr: dot.draw(cr, DOT))
        hdot.set_tooltip_text("Klicken zum Zuklappen")
        header.pack_start(hdot, False, False, 0)
        title = Gtk.Label(label="AudioIQ")
        title.get_style_context().add_class("aiq-title")
        header.pack_start(title, False, False, 0)
        frame.pack_start(header, False, False, 0)

        self.out_box = self._section(frame, "AUSGABE", "audio-speakers-symbolic")
        frame.pack_start(self._separator(), False, False, 0)
        self.in_box = self._section(frame, "EINGABE", "audio-input-microphone-symbolic")
        frame.pack_start(self._separator(), False, False, 0)

        # Transparenz-Schieber
        row = Gtk.Box(spacing=6)
        row.set_margin_start(PAD + 2)
        row.set_margin_end(PAD + 2)
        row.set_tooltip_text("Transparenz des Fensters")
        row.pack_start(Gtk.Image.new_from_icon_name("weather-clear-night-symbolic", Gtk.IconSize.MENU), False, False, 0)
        self.opacity = min(1.0, max(MIN_OPACITY, float(settings.get("panelOpacity", 1.0))))
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, MIN_OPACITY, 1.0, 0.01)
        scale.set_draw_value(False)
        scale.set_value(self.opacity)
        scale.connect("value-changed", self._opacity_changed)
        row.pack_start(scale, True, True, 0)
        self.opacity_label = Gtk.Label()
        self.opacity_label.get_style_context().add_class("aiq-small")
        self.opacity_label.set_width_chars(5)
        self.opacity_label.set_xalign(1)
        row.pack_start(self.opacity_label, False, False, 0)
        frame.pack_start(row, False, False, 0)

        # Save / Reset
        row = Gtk.Box(spacing=6)
        row.set_margin_start(PAD + 2)
        row.set_margin_top(6)
        save = Gtk.Button(label="Save")
        save.set_tooltip_text("Aktuelles Ausgabe- und Eingabegerät merken und künftig automatisch wieder setzen")
        save.connect("clicked", lambda *_: model.save_current())
        self.reset = Gtk.Button(label="Reset")
        self.reset.set_tooltip_text("Gemerkte Geräte vergessen")
        self.reset.connect("clicked", lambda *_: model.reset_saved())
        self.set_button = Gtk.Button(label="Set")
        self.set_button.set_tooltip_text("Gemerkte Geräte wieder einstellen")
        self.set_button.connect("clicked", lambda *_: model.apply_saved())
        self.set_button.set_no_show_all(True)
        for b in (save, self.reset, self.set_button):
            b.get_style_context().add_class("aiq-button")
            b.set_can_focus(False)
            row.pack_start(b, False, False, 0)
        frame.pack_start(row, False, False, 0)
        self.saved_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        self.saved_box.set_margin_start(PAD + 2)
        self.saved_box.set_margin_end(PAD + 2)
        self.saved_box.set_margin_top(3)
        self.saved_box.set_tooltip_text("Diese Geräte setzt AudioIQ automatisch wieder, sobald sie verbunden werden")
        frame.pack_start(self.saved_box, False, False, 0)

        # Autostart
        row = Gtk.Box(spacing=6)
        row.set_margin_start(PAD + 2)
        row.set_margin_end(PAD + 2)
        row.set_margin_top(6)
        row.set_margin_bottom(8)
        row.set_tooltip_text("AudioIQ automatisch starten, wenn du dich anmeldest")
        row.pack_start(Gtk.Image.new_from_icon_name("system-shutdown-symbolic", Gtk.IconSize.MENU), False, False, 0)
        label = Gtk.Label(label="Beim Anmelden starten", xalign=0)
        row.pack_start(label, True, True, 0)
        self.autostart = Gtk.Switch()
        self.autostart.set_valign(Gtk.Align.CENTER)
        self.autostart.set_can_focus(False)
        self.autostart.connect("notify::active", self._autostart_changed)
        row.pack_start(self.autostart, False, False, 0)
        frame.pack_start(row, False, False, 0)

        self.set_opacity(self.opacity)
        self._update_opacity_label()
        self.connect("button-press-event", self._press)
        self.connect("motion-notify-event", lambda _w, e: self.update_drag(e))
        self.connect("button-release-event", self._release)
        self.connect("key-press-event", self._key)
        frame.show_all()
        self.update()

    @staticmethod
    def _separator():
        s = Gtk.Separator()
        s.set_margin_start(PAD)
        s.set_margin_end(PAD)
        s.set_margin_top(6)
        s.set_margin_bottom(6)
        return s

    def _section(self, parent, title, icon):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        head = Gtk.Box(spacing=4)
        head.set_margin_start(PAD + 2)
        head.set_margin_bottom(3)
        img = Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU)
        img.set_opacity(0.6)
        head.pack_start(img, False, False, 0)
        lab = Gtk.Label(label=title, xalign=0)
        lab.get_style_context().add_class("aiq-section")
        head.pack_start(lab, False, False, 0)
        box.pack_start(head, False, False, 0)
        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        rows.set_margin_start(PAD - 4)
        rows.set_margin_end(PAD - 4)
        box.pack_start(rows, False, False, 0)
        parent.pack_start(box, False, False, 0)
        return rows

    def _fill(self, box, devices, current, is_output):
        for child in box.get_children():
            box.remove(child)
        if not devices:
            lab = Gtk.Label(label="Keine Geräte gefunden", xalign=0)
            lab.set_margin_start(6)
            lab.set_opacity(0.6)
            box.pack_start(lab, False, False, 0)
        for d in devices:
            selected = d.uid == current
            button = Gtk.Button()
            button.set_relief(Gtk.ReliefStyle.NONE)
            button.set_can_focus(False)
            ctx = button.get_style_context()
            ctx.add_class("aiq-row")
            if selected:
                ctx.add_class("selected")
            inner = Gtk.Box(spacing=6)
            check = Gtk.Label(label="✓" if selected else "")
            check.set_width_chars(2)
            inner.pack_start(check, False, False, 0)
            name = Gtk.Label(label=d.name, xalign=0)
            name.set_ellipsize(3)  # Pango.EllipsizeMode.MIDDLE
            name.set_max_width_chars(28)
            inner.pack_start(name, True, True, 0)
            button.add(inner)
            button.set_tooltip_text(d.name)
            button.connect("clicked", lambda _b, dev=d: self.model.select(dev, is_output))
            box.pack_start(button, False, False, 0)
        box.show_all()

    def update(self):
        m = self.model
        self._fill(self.out_box, m.outputs, m.current_output, True)
        self._fill(self.in_box, m.inputs, m.current_input, False)
        for child in self.saved_box.get_children():
            self.saved_box.remove(child)
        if m.has_saved:
            for saved, icon in ((m.saved_output, "audio-speakers-symbolic"),
                                (m.saved_input, "audio-input-microphone-symbolic")):
                row = Gtk.Box(spacing=4)
                row.pack_start(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU), False, False, 0)
                lab = Gtk.Label(label=saved["name"] if saved else "–", xalign=0)
                lab.set_ellipsize(3)
                lab.set_max_width_chars(34)
                row.pack_start(lab, True, True, 0)
                row.get_style_context().add_class("aiq-small")
                lab.get_style_context().add_class("aiq-small")
                self.saved_box.pack_start(row, False, False, 0)
        else:
            lab = Gtk.Label(label="Nichts gespeichert", xalign=0)
            lab.get_style_context().add_class("aiq-small")
            self.saved_box.pack_start(lab, False, False, 0)
        self.saved_box.show_all()
        self.reset.set_sensitive(m.has_saved)
        self.set_button.set_visible(m.needs_set)
        self.refresh_autostart()

    def refresh_autostart(self):
        on = autostart.enabled()
        if self.autostart.get_active() != on:
            self._syncing = True
            self.autostart.set_active(on)
            self._syncing = False

    def _autostart_changed(self, switch, _pspec):
        if getattr(self, "_syncing", False):
            return
        autostart.set_enabled(switch.get_active())

    def _opacity_changed(self, scale):
        self.opacity = round(scale.get_value(), 2)
        self.set_opacity(self.opacity)
        self._update_opacity_label()
        # Erst nach einer kurzen Pause speichern, nicht bei jedem Zwischenschritt.
        if getattr(self, "_save_src", None):
            GLib.source_remove(self._save_src)
        self._save_src = GLib.timeout_add(400, self._save_opacity)

    def _save_opacity(self):
        self._save_src = None
        self.settings.set("panelOpacity", self.opacity)
        return False

    def _update_opacity_label(self):
        self.opacity_label.set_text(f"{int(round(self.opacity * 100))} %")

    @property
    def header_dot_origin(self):
        x, y = self.get_position()
        return x + PAD, y + PAD

    def _press(self, _w, event):
        if event.type == Gdk.EventType.BUTTON_PRESS and event.button == 1 and event.y < HEADER:
            self.start_drag(event)
            return True
        return False

    def _release(self, _w, event):
        if event.button != 1:
            return False
        moved = self.end_drag()
        if moved:
            self.on_moved()
        elif moved is False and event.x <= PAD + DOT + 6:
            self.on_collapse()  # Klick auf den Punkt (mit etwas Toleranz)
        return moved is not None

    def _key(self, _w, event):
        if event.keyval == Gdk.KEY_Escape:
            self.on_collapse()
            return True
        return False


# ---------------------------------------------------------------------------
# Tray-Symbol

class Tray:
    """XApp.StatusIcon (Cinnamon, MATE, Xfce unter Mint), sonst AyatanaAppIndicator."""

    def __init__(self, build_menu):
        self._build_menu = build_menu
        self._icon = self._indicator = None
        try:
            gi.require_version("XApp", "1.0")
            from gi.repository import XApp
            self._icon = XApp.StatusIcon()
            self._icon.set_name("audioiq")
            self._icon.set_icon_name(TRAY_ICON)
            self._icon.set_tooltip_text("AudioIQ")
            self._icon.set_visible(True)
        except (ImportError, ValueError):
            try:
                gi.require_version("AyatanaAppIndicator3", "0.1")
                from gi.repository import AyatanaAppIndicator3 as AI
                self._indicator = AI.Indicator.new("audioiq", TRAY_ICON, AI.IndicatorCategory.APPLICATION_STATUS)
                self._indicator.set_status(AI.IndicatorStatus.ACTIVE)
                self._indicator.set_title("AudioIQ")
            except (ImportError, ValueError):
                pass
        self.refresh()

    @property
    def available(self):
        return bool(self._icon or self._indicator)

    def refresh(self):
        if not self.available:
            return
        menu = self._build_menu()
        menu.show_all()
        if self._icon:
            self._icon.set_primary_menu(menu)
            self._icon.set_secondary_menu(menu)
        else:
            self._indicator.set_menu(menu)
        self._menu = menu  # Referenz halten


# ---------------------------------------------------------------------------
# Anwendung

class AudioIQ(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.started = False

    def do_startup(self):
        Gtk.Application.do_startup(self)
        GLib.set_application_name("AudioIQ")
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        if os.path.exists(ICON):
            Gtk.Window.set_default_icon_from_file(ICON)

        self.settings = Settings()
        self.model = AudioModel(self.settings)
        self.placements = PlacementStore(self.settings, DOT)
        self.is_open = bool(self.settings.get("panelOpen", False))
        self.floating_visible = bool(self.settings.get("floatingVisible", True))
        mons = monitors()
        self.anchor = self.placements.resolve(mons) or self._default_anchor(mons)

        self.dot = DotWindow(self, self._open, self._dot_moved, self._popup_menu)
        self.panel = PanelWindow(self, self.model, self.settings, self._close, self._panel_moved)
        self.tray = Tray(self._build_menu)
        self.model.add_listener(self._model_changed)

        screen = Gdk.Screen.get_default()
        screen.connect("monitors-changed", self._screen_changed)
        screen.connect("size-changed", self._screen_changed)

        self.hold()  # läuft auch weiter, wenn gerade kein Fenster sichtbar ist
        for sig in (signal.SIGINT, signal.SIGTERM):
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, self._quit)

    def do_activate(self):
        if self.started:
            # Zweiter Start (z. B. aus dem Menü): Punkt zeigen und Fenster öffnen.
            self.floating_visible = True
            self._open()
            return
        self.started = True
        # Ohne Tray-Symbol muss der Punkt sichtbar bleiben, sonst gäbe es keinen Weg zurück.
        if not self.tray.available:
            self.floating_visible = True
        self._update_windows()

    # Fenster

    def _open(self):
        self.is_open = True
        self._save()
        self._update_windows()

    def _close(self):
        self.is_open = False
        self._save()
        self._update_windows()

    def _update_windows(self):
        if not self.floating_visible:
            self.dot.hide()
            self.panel.hide()
            return
        if self.is_open:
            self.panel.refresh_autostart()  # könnte unter "Startprogramme" geändert worden sein
            self.panel.resize(PANEL_WIDTH, 1)
            w, h = self.panel.get_preferred_size()[1].width, self.panel.get_preferred_size()[1].height
            self.panel.place(*self._panel_origin(w, h))
            self.panel.show()
            self.panel.present_with_time(Gtk.get_current_event_time() or Gdk.CURRENT_TIME)
            self.dot.hide()
        else:
            self.panel.hide()
            self.dot.place(*self.anchor)
            self.dot.show_all()

    def _panel_origin(self, w, h):
        """Das Fenster öffnet so, dass sein Kopfzeilen-Punkt genau auf dem schwebenden Punkt liegt
        (bleibt dabei aber vollständig auf dem Bildschirm)."""
        x, y = self.anchor[0] - PAD, self.anchor[1] - PAD
        mons = monitors()
        m = self.placements.monitor_at(*self.anchor, mons) or (mons[0] if mons else None)
        if not m:
            return x, y
        ax, ay, aw, ah = m[2]
        return int(min(max(x, ax), ax + aw - w)), int(min(max(y, ay), ay + ah - h))

    def _default_anchor(self, mons):
        if not mons:
            return 100, 100
        ax, ay, aw, ah = mons[0][2]
        return ax + aw - 60, ay + 20  # rechts oben

    def _validated(self, x, y):
        mons = monitors()
        m = self.placements.monitor_at(x, y, mons)
        if not m:
            return self._default_anchor(mons)
        return clamp(x, y, m[2], DOT)

    def _dot_moved(self):
        self.anchor = self._validated(*self.dot.get_position())
        self.dot.place(*self.anchor)
        self.placements.remember(*self.anchor, monitors())

    def _panel_moved(self):
        # Wer das Fenster verschiebt, nimmt den Punkt mit.
        self.anchor = self._validated(*self.panel.header_dot_origin)
        self.placements.remember(*self.anchor, monitors())

    def _screen_changed(self, *_):
        # Bildschirm an/aus/umgesteckt: Position neu aus der gemerkten Platzierung berechnen.
        # Die Änderungen kommen oft in mehreren Schritten, daher kurz danach noch einmal.
        self._apply_screen_change()
        GLib.timeout_add(1000, self._apply_screen_change)

    def _apply_screen_change(self):
        mons = monitors()
        if mons:
            self.anchor = self.placements.resolve(mons) or self._validated(*self.anchor)
            self._update_windows()
        return False

    def _model_changed(self):
        self.panel.update()
        self.tray.refresh()

    def _save(self):
        self.settings.set("panelOpen", self.is_open)
        self.settings.set("floatingVisible", self.floating_visible)

    # Menü (Tray und Rechtsklick auf den Punkt)

    def _build_menu(self):
        menu = Gtk.Menu()
        m = self.model
        self._add_section(menu, "Ausgabe", m.outputs, m.current_output, True)
        menu.append(Gtk.SeparatorMenuItem())
        self._add_section(menu, "Eingabe", m.inputs, m.current_input, False)
        menu.append(Gtk.SeparatorMenuItem())
        if m.needs_set:
            item = Gtk.MenuItem(label="Gemerkte Geräte setzen (Set)")
            item.connect("activate", lambda *_: GLib.idle_add(self._apply_saved))
            menu.append(item)
            menu.append(Gtk.SeparatorMenuItem())

        def check(label, active, handler):
            item = Gtk.CheckMenuItem(label=label)
            item.set_active(active)
            item.connect("toggled", handler)
            menu.append(item)

        check("Schwebenden Punkt anzeigen", self.floating_visible, lambda *_: self._toggle_floating())
        check("Beim Anmelden starten", autostart.enabled(), lambda i: self._set_autostart(i.get_active()))
        item = Gtk.MenuItem(label="Punkt-Position zurücksetzen")
        item.connect("activate", lambda *_: self._reset_position())
        menu.append(item)
        menu.append(Gtk.SeparatorMenuItem())
        item = Gtk.MenuItem(label="Über AudioIQ")
        item.connect("activate", lambda *_: self._about())
        menu.append(item)
        item = Gtk.MenuItem(label="AudioIQ beenden")
        item.connect("activate", lambda *_: self._quit())
        menu.append(item)
        return menu

    def _add_section(self, menu, title, devices, current, is_output):
        header = Gtk.MenuItem(label=title)
        header.set_sensitive(False)
        menu.append(header)
        for d in devices:
            item = Gtk.CheckMenuItem(label=d.name)
            item.set_draw_as_radio(True)
            item.set_active(d.uid == current)
            item.connect("activate", lambda _i, dev=d: GLib.idle_add(self._select, dev, is_output))
            menu.append(item)

    def _apply_saved(self):
        self.model.apply_saved()
        return False

    def _select(self, device, is_output):
        self.model.select(device, is_output)
        return False

    def _popup_menu(self, event):
        self.model.refresh()
        menu = self._build_menu()
        menu.show_all()
        menu.attach_to_widget(self.dot, None)
        menu.popup_at_pointer(event)
        self._context_menu = menu

    def _toggle_floating(self):
        self.floating_visible = not self.floating_visible
        if not self.floating_visible and not self.tray.available:
            self.floating_visible = True  # ohne Tray-Symbol nicht ganz verstecken
        self._save()
        self._update_windows()
        GLib.idle_add(self.tray.refresh)

    def _set_autostart(self, on):
        autostart.set_enabled(on)
        self.panel.refresh_autostart()

    def _reset_position(self):
        self.placements.reset()
        mons = monitors()
        self.anchor = self._default_anchor(mons)
        self.placements.remember(*self.anchor, mons)
        self.floating_visible = True
        self._save()
        self._update_windows()
        GLib.idle_add(self.tray.refresh)

    def _about(self):
        dlg = Gtk.AboutDialog(program_name="AudioIQ", version=__version__,
                              comments="Audio-Ausgabe und -Eingabe blitzschnell wechseln.",
                              website=WEBSITE, website_label="www.marcokister.de/AudioIQ",
                              copyright="© 2026 Marco Kister", license_type=Gtk.License.MIT_X11)
        if os.path.exists(ICON):
            dlg.set_logo(GdkPixbuf.Pixbuf.new_from_file_at_size(ICON, 96, 96))
        dlg.set_keep_above(True)
        dlg.connect("response", lambda d, _r: d.destroy())
        dlg.present()

    def _quit(self, *_):
        if self.model._watcher:
            self.model._watcher.stop()
        self.release()
        self.quit()
        return False


def main():
    return AudioIQ().run(None)
