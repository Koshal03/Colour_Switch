"""
Obstacle variety + difficulty progression for the Colour Switch game.

As the score goes up, `stage_for_score()` unlocks new obstacle KINDS and
raises their speed/complexity. `make_obstacle()` builds one obstacle,
picking a kind that is currently unlocked.

Kinds:
  classic - the plain 4-colour rotating ring (always available)
  fast    - spins faster and sometimes reverses direction mid-flight
  drift   - slides left <-> right while it spins ("moving barrier")
  blade   - a ring with spinning decorative blades ("spinning wheel")
  shift   - the 4 colours shuffle position every couple of seconds
  narrow  - a much thicker band, so the safe colour window is smaller
"""

import math
import random

from kivy.graphics import Color, Line

RING_COLORS = [
    (0.93, 0.10, 0.45, 1),   # Pink
    (0.98, 0.85, 0.15, 1),   # Yellow
    (0.20, 0.85, 0.95, 1),   # Cyan
    (0.55, 0.20, 0.85, 1),   # Purple
]

KIND_CLASSIC = "classic"
KIND_FAST = "fast"
KIND_DRIFT = "drift"
KIND_BLADE = "blade"
KIND_SHIFT = "shift"
KIND_NARROW = "narrow"

STAGE_TABLE = [
    # (min_score, name,              kinds unlocked at this point)
    (0,  "WARM UP",          [KIND_CLASSIC]),
    (5,  "GETTING FASTER",   [KIND_CLASSIC, KIND_FAST]),
    (10, "MOVING BARRIERS",  [KIND_CLASSIC, KIND_FAST, KIND_DRIFT]),
    (16, "SPINNING BLADES",  [KIND_CLASSIC, KIND_FAST, KIND_DRIFT, KIND_BLADE]),
    (24, "COLOUR SHIFT",     [KIND_FAST, KIND_DRIFT, KIND_BLADE, KIND_SHIFT]),
    (34, "NARROW GAPS",      [KIND_FAST, KIND_DRIFT, KIND_BLADE, KIND_SHIFT, KIND_NARROW]),
    (50, "CHAOS MODE",       [KIND_FAST, KIND_DRIFT, KIND_BLADE, KIND_SHIFT, KIND_NARROW]),
]


def stage_for_score(score):
    """Returns (name, kinds, speed, drift_amp, narrow_mult, combo_chance)."""
    name, kinds = STAGE_TABLE[0][1], STAGE_TABLE[0][2]
    for min_score, n, k in STAGE_TABLE:
        if score >= min_score:
            name, kinds = n, k
    speed = min(48 + score * 4.5, 300)
    drift_amp = min(14 + score * 1.5, 95)
    narrow_mult = min(1.0 + score * 0.018, 2.0)
    combo_chance = 0.0 if score < 40 else min(0.12 + (score - 40) * 0.01, 0.4)
    return name, kinds, speed, drift_amp, narrow_mult, combo_chance


class Obstacle:

    def __init__(self, world_y, kind, speed, drift_amp, narrow_mult):
        self.world_y = world_y
        self.kind = kind
        self.angle = random.uniform(0, 360)
        self.direction = random.choice([-1, 1])
        self.star_collected = False
        self.color_order = [0, 1, 2, 3]

        self.speed = speed * random.uniform(0.85, 1.15)
        self.thickness_mult = 1.0
        self.offset_x = 0

        self._flip_timer = 0
        self._flip_after = None
        self._drift_amp = 0
        self._drift_phase = random.uniform(0, math.tau)
        self._drift_speed = random.uniform(0.55, 1.05)
        self._blade_angle = self.angle
        self._shift_timer = 0
        self._shift_interval = 2.2

        if kind == KIND_FAST:
            self.speed *= 1.55
            if random.random() < 0.4:
                self._flip_after = random.uniform(1.4, 2.8)
        elif kind == KIND_DRIFT:
            self._drift_amp = drift_amp
        elif kind == KIND_BLADE:
            self.speed *= 1.25
        elif kind == KIND_SHIFT:
            self._shift_interval = max(1.0, 2.4 - random.random())
        elif kind == KIND_NARROW:
            self.thickness_mult = narrow_mult

    def update(self, dt):
        self.angle = (self.angle + self.speed * self.direction * dt) % 360

        if self._flip_after is not None:
            self._flip_timer += dt
            if self._flip_timer >= self._flip_after:
                self._flip_timer = 0
                self.direction *= -1

        if self._drift_amp:
            self._drift_phase += dt * self._drift_speed
            self.offset_x = math.sin(self._drift_phase) * self._drift_amp

        if self.kind == KIND_BLADE:
            self._blade_angle = (self._blade_angle - self.speed * 1.6 * dt) % 360

        if self.kind == KIND_SHIFT:
            self._shift_timer += dt
            if self._shift_timer >= self._shift_interval:
                self._shift_timer = 0
                random.shuffle(self.color_order)

    def get_color_at_angle(self, kivy_angle):
        relative = (kivy_angle - self.angle) % 360
        idx = int(relative // 90) % 4
        return self.color_order[idx]

    def center_x(self, base_cx):
        return base_cx + self.offset_x

    # ----------------------------------------------------
    def draw(self, base_cx, cy, ring_r, ring_w, s):
        cx = self.center_x(base_cx)
        thickness = ring_w * self.thickness_mult

        for i in range(4):
            Color(*RING_COLORS[self.color_order[i]])
            start = self.angle + i * 90
            Line(circle=(cx, cy, ring_r, start, start + 90),
                 width=thickness, cap='none')

        if self.kind == KIND_BLADE:
            Color(1, 1, 1, 0.55)
            for i in range(6):
                a = math.radians(self._blade_angle + i * 60)
                x1 = cx + math.cos(a) * ring_r * 0.30
                y1 = cy + math.sin(a) * ring_r * 0.30
                x2 = cx + math.cos(a) * ring_r * 0.90
                y2 = cy + math.sin(a) * ring_r * 0.90
                Line(points=[x1, y1, x2, y2], width=2.2 * s)

        if self.kind == KIND_NARROW:
            Color(1, 1, 1, 0.14)
            Line(circle=(cx, cy, ring_r - thickness * 0.5 - 3 * s), width=1.4 * s)

        return cx
