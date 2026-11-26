"""
Extra visual effects for the Colour Switch game:
  - Trail: fading circles behind the ball
  - draw_glow: a soft halo behind the ball or a ring
  - StageBanner: the "STAGE UP" text + flash shown when difficulty rises
"""

from kivy.graphics import Color, Ellipse, Rectangle


class Trail:
    def __init__(self, length=16):
        self.length = length
        self.points = []

    def push(self, x, y):
        self.points.append((x, y))
        if len(self.points) > self.length:
            self.points.pop(0)

    def clear(self):
        self.points = []

    def draw(self, color, radius):
        n = len(self.points)
        if n == 0:
            return
        for i, (x, y) in enumerate(self.points):
            f = (i + 1) / n
            Color(color[0], color[1], color[2], 0.32 * f * f)
            r = radius * (0.4 + 0.6 * f)
            Ellipse(pos=(x - r / 2, y - r / 2), size=(r, r))


def draw_glow(cx, cy, radius, color, layers=4, strength=0.06):
    for i in range(layers, 0, -1):
        Color(color[0], color[1], color[2], strength * (layers - i + 1) / layers)
        r = radius * (1 + i * 0.45)
        Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))


class StageBanner:
    """Shows a fading 'STAGE UP - <name>' banner across the screen."""

    IN, HOLD, OUT = 0.35, 1.6, 0.55
    TOTAL = IN + HOLD + OUT

    def __init__(self, texts):
        self.t = texts
        self.timer = 0
        self.text = ""

    def show(self, text):
        self.text = text
        self.timer = self.TOTAL

    @property
    def active(self):
        return self.timer > 0

    def update(self, dt):
        if self.timer > 0:
            self.timer = max(0, self.timer - dt)

    def _alpha(self):
        elapsed = self.TOTAL - self.timer
        if elapsed < self.IN:
            return elapsed / self.IN
        if elapsed < self.IN + self.HOLD:
            return 1.0
        remaining = self.TOTAL - elapsed
        return max(0.0, remaining / self.OUT)

    def draw(self, cx, cy, s, width):
        if not self.active:
            return
        a = self._alpha()

        Color(0, 0, 0, 0.4 * a)
        Rectangle(pos=(0, cy - 55 * s), size=(width, 110 * s))

        Color(0.98, 0.85, 0.15, a)
        Rectangle(pos=(0, cy - 55 * s), size=(width, 3 * s))
        Rectangle(pos=(0, cy + 52 * s), size=(width, 3 * s))

        self.t.draw("STAGE UP!", cx, cy + 18 * s, 26 * s, (1, 1, 1, a), True)
        self.t.draw(self.text, cx, cy - 18 * s, 17 * s, (0.30, 0.9, 1, a), True)


class ScreenFlash:
    """A quick full-screen colour flash (used on stage changes)."""

    def __init__(self):
        self.timer = 0
        self.duration = 0.35
        self.color = (1, 1, 1)

    def trigger(self, color, duration=0.35):
        self.color = color
        self.duration = duration
        self.timer = duration

    def update(self, dt):
        if self.timer > 0:
            self.timer = max(0, self.timer - dt)

    def draw(self, width, height):
        if self.timer <= 0:
            return
        a = 0.28 * (self.timer / self.duration)
        Color(self.color[0], self.color[1], self.color[2], a)
        Rectangle(pos=(0, 0), size=(width, height))
