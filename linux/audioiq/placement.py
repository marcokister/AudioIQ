"""Position des Punktes pro Bildschirm.

Gemerkt wird der Abstand zur nächstgelegenen waagrechten und senkrechten Kante des
Arbeitsbereichs (ohne Panel). So bleibt der Punkt z. B. "rechts oben", auch wenn sich
Auflösung oder Anordnung der Bildschirme ändern. Wird ein Monitor abgeschaltet, wartet der
Punkt an der gleichen Ecke eines anderen Bildschirms und kehrt zurück, sobald er wieder da ist.

Koordinaten wie in GTK: Ursprung oben links, y nach unten. Rechtecke sind (x, y, w, h).
"""


def placement_for(x, y, area, display, size):
    ax, ay, aw, ah = area
    from_right = x + size / 2 > ax + aw / 2
    from_bottom = y + size / 2 > ay + ah / 2
    return {
        "display": display,
        "fromRight": from_right,
        "fromBottom": from_bottom,
        "dx": (ax + aw - (x + size)) if from_right else (x - ax),
        "dy": (ay + ah - (y + size)) if from_bottom else (y - ay),
    }


def point_for(p, area, size):
    ax, ay, aw, ah = area
    x = ax + aw - size - p["dx"] if p["fromRight"] else ax + p["dx"]
    y = ay + ah - size - p["dy"] if p["fromBottom"] else ay + p["dy"]
    return clamp(x, y, area, size)


def clamp(x, y, area, size):
    ax, ay, aw, ah = area
    return (int(min(max(x, ax), ax + aw - size)), int(min(max(y, ay), ay + ah - size)))


def overlap(a, b):
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(w, 0) * max(h, 0)


class PlacementStore:
    """`monitors` ist eine Liste von (id, geometry, workarea); der erste ist der Hauptbildschirm."""

    def __init__(self, settings, size):
        self._settings = settings
        self._size = size
        raw = settings.get("placements")
        self.placements = raw if isinstance(raw, dict) else {}
        self.last_display = settings.get("lastDisplay")

    @property
    def empty(self):
        return not self.placements

    def monitor_at(self, x, y, monitors):
        rect = (x, y, self._size, self._size)
        best = max(monitors, key=lambda m: overlap(m[1], rect), default=None)
        return best if best and overlap(best[1], rect) > 0 else None

    def remember(self, x, y, monitors):
        m = self.monitor_at(x, y, monitors)
        if not m:
            return
        p = placement_for(x, y, m[2], m[0], self._size)
        self.placements[m[0]] = p
        self.last_display = m[0]
        self._settings.set("placements", self.placements)
        self._settings.set("lastDisplay", self.last_display)

    def reset(self):
        self.placements = {}
        self.last_display = None
        self._settings.set("placements", None)
        self._settings.set("lastDisplay", None)

    def resolve(self, monitors):
        """Position für die aktuelle Bildschirm-Konfiguration, oder None."""
        if not monitors:
            return None
        by_id = {m[0]: m for m in monitors}
        # 1. Der Bildschirm, auf dem zuletzt abgelegt wurde, ist da.
        last = self.last_display
        if last in by_id and last in self.placements:
            return point_for(self.placements[last], by_id[last][2], self._size)
        # 2. Für einen anderen vorhandenen Bildschirm gibt es eine gemerkte Position.
        for m in monitors:
            if m[0] in self.placements:
                return point_for(self.placements[m[0]], m[2], self._size)
        # 3. Gemerkten Abstand zur Ecke auf den Hauptbildschirm übertragen.
        if last in self.placements:
            return point_for(self.placements[last], monitors[0][2], self._size)
        return None
