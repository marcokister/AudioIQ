"""Zeichnet den runden AudioIQ-Punkt mit cairo: Farbverlaufs-Ring, dunkler Glas-Kern und
leuchtende Wellenform (wie in der Mac-Version)."""

import math

import cairo

CYAN = (0.20, 0.85, 1.00)
BLUE = (0.25, 0.45, 1.00)
VIOLET = (0.62, 0.32, 1.00)
PINK = (1.00, 0.35, 0.70)
_RING = [CYAN, BLUE, VIOLET, PINK, CYAN]
_BARS = [0.30, 0.62, 1.00, 0.72, 0.42, 0.86, 0.50, 0.28]


def _lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _ring_color(frac):
    frac = frac % 1.0
    pos = frac * (len(_RING) - 1)
    i = min(int(pos), len(_RING) - 2)
    return _lerp(_RING[i], _RING[i + 1], pos - i)


def draw(cr, size, x=0.0, y=0.0):
    cr.save()
    cr.translate(x, y)
    c = size / 2
    ring = max(2.0, size * 0.085)

    # Leuchtender Ring (Winkel-Farbverlauf aus vielen kleinen Segmenten)
    steps = 96
    for i in range(steps):
        a0 = 2 * math.pi * i / steps
        a1 = 2 * math.pi * (i + 1) / steps + 0.02
        cr.set_source_rgb(*_ring_color(i / steps))
        cr.move_to(c, c)
        cr.arc(c, c, c, a0, a1)
        cr.close_path()
        cr.fill()

    # Dunkler Glas-Kern
    r = c - ring
    g = cairo.RadialGradient(c, size * 0.3, 0, c, size * 0.3, size * 0.6)
    g.add_color_stop_rgb(0, 0.17, 0.19, 0.34)
    g.add_color_stop_rgb(1, 0.04, 0.05, 0.11)
    cr.set_source(g)
    cr.arc(c, c, r, 0, 2 * math.pi)
    cr.fill()

    # Glanzlicht oben
    hl = cairo.LinearGradient(0, ring + 1, 0, c)
    hl.add_color_stop_rgba(0, 1, 1, 1, 0.22)
    hl.add_color_stop_rgba(1, 1, 1, 1, 0)
    cr.set_source(hl)
    cr.arc(c, c, r - 1, 0, 2 * math.pi)
    cr.fill()

    # Wellenform
    width = size * 0.46
    n = len(_BARS)
    gap = width / n
    bar = max(1.0, gap * 0.55)
    left = c - width / 2 + gap / 2
    max_h = size * 0.40
    wave = cairo.LinearGradient(c - width / 2, 0, c + width / 2, 0)
    wave.add_color_stop_rgb(0, *CYAN)
    wave.add_color_stop_rgb(0.5, *VIOLET)
    wave.add_color_stop_rgb(1, *PINK)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)

    def bars():
        for i, h in enumerate(_BARS):
            bx = left + i * gap
            half = max(h * max_h / 2 - bar / 2, 0.01)
            cr.move_to(bx, c - half)
            cr.line_to(bx, c + half)

    # weicher Schein
    for extra, alpha in ((size * 0.10, 0.07), (size * 0.05, 0.12)):
        cr.set_source_rgba(*CYAN, alpha)
        cr.set_line_width(bar + max(1.0, extra))
        bars()
        cr.stroke()
    cr.set_source(wave)
    cr.set_line_width(bar)
    bars()
    cr.stroke()
    cr.restore()


def png(path, size):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surface)
    cr.set_antialias(cairo.ANTIALIAS_BEST)
    draw(cr, size)
    surface.write_to_png(path)
