"""
Daily Reward spin wheel for the Colour Switch game.

Once every 24 real hours, the player can spin a wheel of coin prizes.
This is entirely client-side -- no server, no account, works offline --
the cooldown is timed against the device's real clock (time.time()), not
the game's frame clock, since it has to survive the app being closed.
"""

import math
import random
import time

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Mesh, RoundedRectangle

from ui_helpers import (CYAN, PINK, YELLOW, PURPLE, GREEN, WHITE, GREY,
                        draw_background, glow_panel, draw_back_arrow)

GOLD = (1.0, 0.78, 0.20, 1)

# Coin value + weight (higher weight = more common) for each of the 8 slices.
# Order matters -- it's the visual order around the wheel, clockwise from top.
WHEEL_SLICES = [
    (50,  10), (20, 14), (100, 6), (30, 12),
    (200, 3),  (40, 12), (500, 1), (25, 12),
]
SLICE_COLORS = [CYAN, PINK, YELLOW, PURPLE, GREEN, CYAN, GOLD, PINK]
N = len(WHEEL_SLICES)
SLICE_DEG = 360.0 / N

COOLDOWN_SECONDS = 24 * 60 * 60
SPIN_DURATION = 3.2


def _draw_pie_slice(cx, cy, r, a0, a1, color, steps=10):
    Color(*color)
    verts = [cx, cy, 0, 0]
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        verts.extend([cx + r * math.cos(a), cy + r * math.sin(a), 0, 0])
    Mesh(vertices=verts, indices=list(range(steps + 2)), mode='triangle_fan')


class DailyRewardState:
    """Persisted cooldown + coin granting. Kept separate from the screen so
    main.py can check is_ready() without needing the screen constructed."""

    def __init__(self, store, wallet):
        self.store = store
        self.wallet = wallet
        self.last_claim = 0
        self._load()

    def _load(self):
        try:
            if self.store.exists("daily_reward"):
                self.last_claim = float(
                    self.store.get("daily_reward").get("last_claim", 0))
        except Exception:
            pass

    def _save(self):
        try:
            self.store.put("daily_reward", last_claim=self.last_claim)
        except Exception:
            pass

    def seconds_until_ready(self):
        remaining = COOLDOWN_SECONDS - (time.time() - self.last_claim)
        return max(0.0, remaining)

    def is_ready(self):
        return self.seconds_until_ready() <= 0

    def claim(self, coins):
        self.wallet.add_coins(coins)
        self.last_claim = time.time()
        self._save()

    @staticmethod
    def format_countdown(seconds):
        seconds = int(seconds)
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return "%02d:%02d:%02d" % (h, m, s)


class DailyRewardScreen:
    DW, DH = 400, 700

    def __init__(self, texts, state):
        self.t = texts
        self.state = state
        self.rects = {}
        self.wheel_angle = 0.0
        self.spinning = False
        self.spin_start_angle = 0.0
        self.spin_target_angle = 0.0
        self.spin_elapsed = 0.0
        self.won_amount = None
        self.won_flash = 0.0

    def update(self, dt):
        if self.spinning:
            self.spin_elapsed += dt
            f = min(1.0, self.spin_elapsed / SPIN_DURATION)
            eased = 1 - (1 - f) ** 3   # ease-out cubic
            self.wheel_angle = (self.spin_start_angle
                               + eased * (self.spin_target_angle - self.spin_start_angle))
            if f >= 1.0:
                self.spinning = False
                self.won_flash = 2.0
        if self.won_flash > 0:
            self.won_flash = max(0, self.won_flash - dt)
        self._finish_if_needed()

    # ------------------------------------------------------------
    def start_spin(self):
        if self.spinning or not self.state.is_ready():
            return
        self.won_amount = None

        coins_list = [c for c, w in WHEEL_SLICES]
        weights = [w for c, w in WHEEL_SLICES]
        idx = random.choices(range(N), weights=weights, k=1)[0]
        self.won_amount = coins_list[idx]

        # pointer is fixed at the top (world angle 90 degrees); find the
        # wheel rotation that puts the middle of slice `idx` there.
        slice_mid = idx * SLICE_DEG + SLICE_DEG / 2
        desired_mod = (90 - slice_mid) % 360

        self.spin_start_angle = self.wheel_angle
        full_spins = 5
        target = (self.spin_start_angle
                 + full_spins * 360
                 + ((desired_mod - self.spin_start_angle) % 360))

        self.spin_target_angle = target
        self.spin_elapsed = 0.0
        self.spinning = True

    def _finish_if_needed(self):
        if not self.spinning and self.won_amount is not None and self.won_flash <= 0:
            self.state.claim(self.won_amount)
            self.won_amount = None

    # ------------------------------------------------------------
    def draw(self):
        W, H = Window.size
        s = min(W / self.DW, H / self.DH)
        ox = (W - self.DW * s) / 2
        oy = (H - self.DH * s) / 2
        t = self.t

        draw_background(W, H)

        bx, by, br = ox + 40 * s, oy + 640 * s, 22 * s
        self.rects["back"] = (bx - br * 1.3, by - br * 1.3, br * 2.6, br * 2.6)
        Color(1, 1, 1, 0.15)
        Ellipse(pos=(bx - br, by - br), size=(br * 2, br * 2))
        draw_back_arrow(bx, by, br * 0.5, WHITE)
        t.draw("DAILY REWARD", ox + 235 * s, oy + 640 * s, 24 * s, WHITE, True)

        cx, cy, r = ox + 200 * s, oy + 400 * s, 130 * s

        # pointer
        Color(*GOLD)
        Ellipse(pos=(cx - 10 * s, cy + r - 6 * s), size=(20 * s, 20 * s))

        # wheel slices
        for i, (coins, _w) in enumerate(WHEEL_SLICES):
            a0 = i * SLICE_DEG + self.wheel_angle
            a1 = a0 + SLICE_DEG
            _draw_pie_slice(cx, cy, r, a0, a1, SLICE_COLORS[i])
            mid = math.radians((a0 + a1) / 2)
            lx = cx + r * 0.62 * math.cos(mid)
            ly = cy + r * 0.62 * math.sin(mid)
            t.draw(str(coins), lx, ly, 15 * s, (0.04, 0.06, 0.1, 1), True)

        Color(0.04, 0.05, 0.11, 1)
        Ellipse(pos=(cx - r * 0.16, cy - r * 0.16), size=(r * 0.32, r * 0.32))
        Color(*GOLD)
        Line(circle=(cx, cy, r), width=3 * s)
        Line(circle=(cx, cy, r * 0.16), width=2 * s)

        # spin / status button
        bw, bh = 220 * s, 60 * s
        sbx, sby = cx - bw / 2, oy + 150 * s
        ready = self.state.is_ready() and not self.spinning and self.won_amount is None
        self.rects["spin"] = (sbx, sby, bw, bh) if ready else None

        if self.spinning:
            Color(0.35, 0.36, 0.4, 1)
            RoundedRectangle(pos=(sbx, sby), size=(bw, bh), radius=[bh / 2])
            t.draw("SPINNING\u2026", cx, sby + bh / 2, 18 * s, WHITE, True)
        elif self.won_amount is not None:
            Color(*GREEN)
            RoundedRectangle(pos=(sbx, sby), size=(bw, bh), radius=[bh / 2])
            t.draw("+%d COINS!" % self.won_amount, cx, sby + bh / 2, 20 * s,
                   (0.04, 0.06, 0.1, 1), True)
        elif ready:
            Color(*GOLD)
            RoundedRectangle(pos=(sbx, sby), size=(bw, bh), radius=[bh / 2])
            t.draw("SPIN", cx, sby + bh / 2, 22 * s, (0.04, 0.06, 0.1, 1), True)
        else:
            Color(0.3, 0.32, 0.4, 1)
            RoundedRectangle(pos=(sbx, sby), size=(bw, bh), radius=[bh / 2])
            t.draw("COME BACK IN", cx, sby + bh * 0.65, 12 * s, GREY, True)
            t.draw(self.state.format_countdown(self.state.seconds_until_ready()),
                   cx, sby + bh * 0.32, 18 * s, WHITE, True)

        t.draw("One free spin every 24 hours", cx, oy + 60 * s, 12 * s, GREY, True)

    # ------------------------------------------------------------
    @staticmethod
    def _inside(rect, x, y):
        if not rect:
            return False
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def handle_touch(self, x, y):
        """Returns "back" to leave the screen, else None."""
        if self._inside(self.rects.get("back"), x, y):
            return "back"
        if self._inside(self.rects.get("spin"), x, y):
            self.start_spin()
        return None
