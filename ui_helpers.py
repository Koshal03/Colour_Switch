"""
Shared drawing helpers used by dashboard.py and settings.py.
Every function must be called while a canvas context is open
(i.e. inside `with self.canvas:`).
"""

import math

from kivy.core.text import Label as CoreLabel
from kivy.graphics import (Color, Ellipse, Line, Rectangle,
                           RoundedRectangle, Mesh, Triangle)

CYAN = (0.20, 0.85, 0.95, 1)
PINK = (0.93, 0.10, 0.45, 1)
YELLOW = (0.98, 0.85, 0.15, 1)
PURPLE = (0.55, 0.20, 0.85, 1)
GREEN = (0.15, 0.75, 0.35, 1)
WHITE = (1, 1, 1, 1)
GREY = (0.65, 0.68, 0.78, 1)
RING_COLORS = [PINK, YELLOW, CYAN, PURPLE]


class TextCache:
    """Creates each text texture once (white) and tints it when drawing."""

    def __init__(self):
        self.cache = {}

    def texture(self, text, size, bold=False):
        size = max(6, int(size))
        key = (text, size, bold)
        tex = self.cache.get(key)
        if tex is None:
            label = CoreLabel(text=text, font_size=size, bold=bold,
                              color=(1, 1, 1, 1))
            label.refresh()
            tex = label.texture
            if len(self.cache) > 300:
                self.cache.clear()
            self.cache[key] = tex
        return tex

    def draw(self, text, cx, cy, size, color=WHITE, bold=False,
             anchor="center"):
        tex = self.texture(text, size, bold)
        Color(*color)
        if anchor == "center":
            x = cx - tex.width / 2
        elif anchor == "left":
            x = cx
        else:
            x = cx - tex.width
        Rectangle(texture=tex, pos=(x, cy - tex.height / 2), size=tex.size)
        return tex.width


# ------------------------------------------------------------
# BACKGROUND + PANELS
# ------------------------------------------------------------

def draw_background(W, H):
    m = min(W, H)
    Color(0.04, 0.05, 0.11, 1)
    Rectangle(pos=(0, 0), size=(W, H))

    r = m * 0.27
    lw = m * 0.07
    arcs = [((0, 0), 0, 45, CYAN), ((0, 0), 45, 90, YELLOW),
            ((W, H), 180, 225, PINK), ((W, H), 225, 270, YELLOW),
            ((W, 0), 270, 315, PURPLE), ((W, 0), 315, 360, CYAN)]
    for (cx, cy), a0, a1, c in arcs:
        Color(c[0], c[1], c[2], 0.9)
        Line(circle=(cx, cy, r, a0, a1), width=lw, cap='none')

    dots = [(0.10, 0.78, YELLOW, 6), (0.05, 0.40, PINK, 8),
            (0.93, 0.60, CYAN, 9), (0.22, 0.30, CYAN, 5),
            (0.80, 0.85, PINK, 5), (0.88, 0.22, YELLOW, 5)]
    for fx, fy, c, rad in dots:
        rad = rad * m / 400.0
        Color(*c)
        Ellipse(pos=(W * fx - rad, H * fy - rad), size=(rad * 2, rad * 2))


def glow_panel(x, y, w, h, color, s, radius=14):
    r = radius * s
    Color(0.04, 0.06, 0.15, 0.92)
    RoundedRectangle(pos=(x, y), size=(w, h), radius=[r])
    for width, alpha in ((7, 0.10), (4, 0.22), (1.6, 0.95)):
        Color(color[0], color[1], color[2], alpha)
        Line(rounded_rectangle=(x, y, w, h, r), width=width * s)


# ------------------------------------------------------------
# ICONS (all drawn with shapes - no image files needed)
# ------------------------------------------------------------

def draw_star(cx, cy, r, color):
    Color(*color)
    verts = [cx, cy, 0, 0]
    for i in range(11):
        rr = r if i % 2 == 0 else r * 0.45
        a = math.radians(90 + i * 36)
        verts.extend([cx + rr * math.cos(a), cy + rr * math.sin(a), 0, 0])
    Mesh(vertices=verts, indices=list(range(12)), mode='triangle_fan')


def draw_crown(cx, cy, size, color):
    Color(*color)
    w, h = size * 2.0, size * 1.5
    x0, y0 = cx - w / 2, cy - h / 2
    pts = [(0, 0), (1, 0), (1, .7), (.75, .4), (.5, 1), (.25, .4), (0, .7)]
    verts = []
    for px, py in [(.5, .3)] + pts + [pts[0]]:
        verts.extend([x0 + px * w, y0 + py * h, 0, 0])
    Mesh(vertices=verts, indices=list(range(len(verts) // 4)),
         mode='triangle_fan')


def draw_mini_ring(cx, cy, r, width, angle=0):
    for i in range(4):
        Color(*RING_COLORS[i])
        Line(circle=(cx, cy, r, angle + i * 90, angle + i * 90 + 90),
             width=width, cap='none')


def draw_bolt(cx, cy, s, color):
    Color(*color)
    Line(points=[cx + s * .3, cy + s, cx - s * .4, cy - s * .1,
                 cx + s * .1, cy - s * .1, cx - s * .3, cy - s],
         width=max(1.5, s * .3), joint='round')


def draw_play_triangle(cx, cy, s, color):
    Color(*color)
    Triangle(points=[cx - s * .6, cy - s, cx - s * .6, cy + s,
                     cx + s * .9, cy])


def draw_gear(cx, cy, r, color, hole_color=(0.15, 0.75, 0.35, 1)):
    Color(*color)
    Line(circle=(cx, cy, r * 0.55), width=max(1.2, r * 0.20))
    for i in range(6):
        a = math.radians(i * 60)
        Line(points=[cx + math.cos(a) * r * 0.68, cy + math.sin(a) * r * 0.68,
                     cx + math.cos(a) * r * 0.95, cy + math.sin(a) * r * 0.95],
             width=max(1.4, r * 0.22))


def draw_back_arrow(cx, cy, s, color):
    Color(*color)
    Line(points=[cx + s * .4, cy + s * .8, cx - s * .4, cy,
                 cx + s * .4, cy - s * .8], width=max(2, s * .28),
         joint='round', cap='round')


def draw_share_icon(cx, cy, s, color):
    Color(*color)
    a = (cx - s * .8, cy)
    b = (cx + s * .8, cy + s * .8)
    c = (cx + s * .8, cy - s * .8)
    Line(points=[b[0], b[1], a[0], a[1], c[0], c[1]], width=max(1.5, s * .2))
    for px, py in (a, b, c):
        Ellipse(pos=(px - s * .3, py - s * .3), size=(s * .6, s * .6))


def draw_mail_icon(cx, cy, s, color):
    Color(*color)
    Line(rectangle=(cx - s, cy - s * .7, s * 2, s * 1.4), width=max(1.5, s * .15))
    Line(points=[cx - s, cy + s * .7, cx, cy - s * .1, cx + s, cy + s * .7],
         width=max(1.5, s * .15))


def draw_speaker(cx, cy, s, color, muted=False):
    Color(*color)
    Rectangle(pos=(cx - s, cy - s * .3), size=(s * .6, s * .6))
    Triangle(points=[cx - s * .4, cy, cx + s * .2, cy + s * .8,
                     cx + s * .2, cy - s * .8])
    if not muted:
        Line(circle=(cx + s * .2, cy, s * .7, 50, 130), width=max(1.5, s * .15))
        Line(circle=(cx + s * .2, cy, s * 1.1, 50, 130), width=max(1.5, s * .15))
    else:
        Color(*PINK)
        Line(points=[cx - s, cy + s, cx + s * 1.1, cy - s], width=max(2, s * .2))


def draw_person(cx, cy, s, color):
    Color(*color)
    Ellipse(pos=(cx - s * 0.35, cy + s * 0.05), size=(s * 0.7, s * 0.7))
    Line(circle=(cx, cy - s * 0.55, s * 0.62, 20, 160), width=max(1.5, s * 0.22))


def draw_gift(cx, cy, s, color):
    Color(*color)
    Line(rectangle=(cx - s, cy - s * 0.7, s * 2, s * 1.4), width=max(1.5, s * 0.16))
    Line(points=[cx, cy - s * 0.7, cx, cy + s * 0.7], width=max(1.5, s * 0.16))
    Line(points=[cx - s, cy + s * 0.25, cx + s, cy + s * 0.25], width=max(1.5, s * 0.16))
    Line(circle=(cx - s * 0.4, cy + s * 0.7, s * 0.32), width=max(1.4, s * 0.14))
    Line(circle=(cx + s * 0.4, cy + s * 0.7, s * 0.32), width=max(1.4, s * 0.14))


def draw_diamond(cx, cy, s, color):
    Color(*color)
    Line(points=[cx - s, cy + s * 0.15, cx - s * 0.4, cy + s * 0.9,
                 cx + s * 0.4, cy + s * 0.9, cx + s, cy + s * 0.15,
                 cx, cy - s * 0.9, cx - s, cy + s * 0.15],
         width=max(1.4, s * 0.16), joint='round')
    Line(points=[cx - s, cy + s * 0.15, cx + s, cy + s * 0.15], width=max(1.2, s * 0.12))
    Line(points=[cx, cy - s * 0.9, cx, cy + s * 0.9], width=max(1.2, s * 0.1))


def draw_trophy(cx, cy, s, color):
    Color(*color)
    Line(rounded_rectangle=(cx - s * 0.55, cy - s * 0.1, s * 1.1, s * 0.9, s * 0.15),
         width=max(1.5, s * 0.16))
    Line(circle=(cx - s * 0.75, cy + s * 0.55, s * 0.28, 90, 270), width=max(1.3, s * 0.13))
    Line(circle=(cx + s * 0.75, cy + s * 0.55, s * 0.28, -90, 90), width=max(1.3, s * 0.13))
    Line(points=[cx - s * 0.2, cy - s * 0.1, cx - s * 0.2, cy - s * 0.5,
                 cx + s * 0.2, cy - s * 0.5, cx + s * 0.2, cy - s * 0.1],
         width=max(1.3, s * 0.13))
    Line(points=[cx - s * 0.45, cy - s * 0.5, cx + s * 0.45, cy - s * 0.5],
         width=max(1.5, s * 0.16))


def draw_medal(cx, cy, r, color, label):
    Color(*color)
    Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
    Color(0, 0, 0, 0.28)
    Line(circle=(cx, cy, r * 0.82), width=max(1, r * 0.1))


def draw_chest(cx, cy, s, color):
    Color(0.55, 0.30, 0.10, 1)
    RoundedRectangle(pos=(cx - s, cy - s * 0.65), size=(s * 2, s * 0.9),
                     radius=[s * 0.12])
    Color(*color)
    Line(circle=(cx, cy - s * 0.2, s * 1.02, 15, 165), width=max(1.6, s * 0.18))
    Color(1, 0.9, 0.4, 1)
    Ellipse(pos=(cx - s * 0.12, cy - s * 0.28), size=(s * 0.24, s * 0.24))