"""
Dashboard (home screen) for the Colour Switch game, styled after the
reference mockup: top bar (credit / ads / settings / profile), the
spinning wheel + PLAY button, a live leaderboard panel, a quick-actions
grid, and a Remove Ads banner.

Portrait gets the full mockup-style layout; landscape gets a simpler
adapted layout (same buttons, laid out for a wide screen).

main.py uses it like this:
    dashboard.update(dt)
    dashboard.draw(best, last, games_played, coins, ads_removed,
                   leaderboard_rows, logged_in)
    dashboard.hit(x, y)  ->  "play" / "settings" / "store" / "profile" /
                             "leaderboard" / "daily_reward" / "remove_ads" / None

`leaderboard_rows` is a list of up to 5 dicts: {"name": str, "score": int},
already ordered best-first. Pass an empty list while it's still loading.
"""

import math

from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle

from ui_helpers import (CYAN, PINK, YELLOW, PURPLE, GREEN, WHITE, GREY,
                        draw_background, glow_panel, draw_crown, draw_star,
                        draw_mini_ring, draw_bolt, draw_play_triangle,
                        draw_gear, draw_person, draw_gift, draw_diamond,
                        draw_trophy, draw_medal, draw_chest)

CREDIT = "KOSHAL"                      # <- change "POWERED BY" name here
TAGLINE = "TAP  \u2022  CHANGE  \u2022  SURVIVE"
DARK_TEXT = (0.10, 0.08, 0.25, 1)
GOLD = (1.0, 0.78, 0.20, 1)
MEDAL_COLORS = [GOLD, (0.75, 0.78, 0.82, 1), (0.80, 0.50, 0.25, 1)]


def _draw_coin_icon(cx, cy, r):
    Color(*GOLD)
    Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
    Color(0.55, 0.36, 0.02, 1)
    Line(circle=(cx, cy, r * 0.68), width=max(1, r * 0.16))


def _draw_shop_icon(cx, cy, s, color):
    w, h = s * 1.5, s * 1.2
    Color(*color)
    Line(points=[cx - w / 2, cy + h * 0.3, cx - w * 0.35, cy + h * 0.75,
                 cx + w * 0.35, cy + h * 0.75, cx + w / 2, cy + h * 0.3],
         width=max(1.4, s * 0.14), joint='round')
    Line(rectangle=(cx - w / 2, cy - h * 0.55, w, h * 0.85), width=max(1.4, s * 0.14))
    Line(circle=(cx, cy + h * 0.05, w * 0.16), width=max(1.2, s * 0.12))


def _draw_no_ads_icon(cx, cy, s, color):
    Color(*color)
    Line(rectangle=(cx - s, cy - s * 0.55, s * 2, s * 1.1), width=max(1.3, s * 0.14))
    Line(points=[cx - s * 0.9, cy + s * 0.9, cx - s * 0.4, cy + s * 0.55],
         width=max(1.3, s * 0.14))
    Line(points=[cx + s * 0.4, cy + s * 0.55, cx + s * 0.9, cy + s * 0.9],
         width=max(1.3, s * 0.14))


class Dashboard:

    def __init__(self, texts):
        self.t = texts
        self.angle = 0
        self.pulse = 0
        self.play_rect = None
        self.gear_rect = None
        self.store_rect = None
        self.profile_rect = None
        self.leaderboard_rect = None
        self.daily_reward_rect = None
        self.remove_ads_rect = None
        self.ads_badge_rect = None

    def update(self, dt):
        self.angle = (self.angle + 70 * dt) % 360
        self.pulse += dt

    # --------------------------------------------------------
    def _layout(self):
        W, H = Window.size
        land = W > H * 1.1
        bw, bh = (700, 400) if land else (400, 700)
        s = min(W / bw, H / bh)
        return land, s, (W - bw * s) / 2, (H - bh * s) / 2

    def _title_line(self, word, cx, cy, size, colors, s, ox, oy):
        px = int(size * s)
        widths = [self.t.texture(ch, px, True).width for ch in word]
        total = sum(widths)
        x = ox + cx * s - total / 2
        for ch, w, c in zip(word, widths, colors):
            self.t.draw(ch, x, oy + cy * s, px, c, True, "left")
            x += w

    # --------------------------------------------------------
    def draw(self, best, last, games, coins=0, ads_removed=False,
             leaderboard_rows=None, logged_in=False):
        leaderboard_rows = leaderboard_rows or []
        land, s, ox, oy = self._layout()
        if land:
            self._draw_landscape(s, ox, oy, best, last, games, coins,
                                 ads_removed)
        else:
            self._draw_portrait(s, ox, oy, best, last, games, coins,
                                ads_removed, leaderboard_rows, logged_in)

    # ==========================================================
    # PORTRAIT (matches the reference mockup)
    # ==========================================================
    def _draw_portrait(self, s, ox, oy, best, last, games, coins,
                       ads_removed, leaderboard_rows, logged_in):
        W, H = Window.size
        t = self.t
        cx = 200

        def R(x, y, w, h):
            return (ox + x * s, oy + y * s, w * s, h * s)

        draw_background(W, H)

        # ---- top bar: credit / ads badge / gear / profile ----
        x, y, w, h = R(10, 656, 150, 28)
        glow_panel(x, y, w, h, CYAN, s, 10)
        tw = t.draw("POWERED BY ", x + 8 * s, y + h / 2, 10 * s, WHITE, True, "left")
        t.draw(CREDIT, x + 8 * s + tw, y + h / 2, 11 * s, YELLOW, True, "left")

        ax, ay, ar = ox + 232 * s, oy + 670 * s, 15 * s
        self.ads_badge_rect = (ax - ar * 1.3, ay - ar * 1.3, ar * 2.6, ar * 2.6)
        Color(*(GREEN if ads_removed else (0.85, 0.25, 0.35, 1)))
        Ellipse(pos=(ax - ar, ay - ar), size=(ar * 2, ar * 2))
        if ads_removed:
            _draw_no_ads_icon(ax, ay, ar * 0.55, WHITE)
        else:
            t.draw("AD", ax, ay, 10 * s, WHITE, True)

        gx, gy, gr = ox + 278 * s, oy + 670 * s, 15 * s
        self.gear_rect = (gx - gr * 1.3, gy - gr * 1.3, gr * 2.6, gr * 2.6)
        Color(*PURPLE)
        Ellipse(pos=(gx - gr, gy - gr), size=(gr * 2, gr * 2))
        draw_gear(gx, gy, gr * 0.7, WHITE)

        px_, py_, pr = ox + 324 * s, oy + 670 * s, 15 * s
        self.profile_rect = (px_ - pr * 1.3, py_ - pr * 1.3, pr * 2.6, pr * 2.6)
        Color(*(GREEN if logged_in else CYAN))
        Ellipse(pos=(px_ - pr, py_ - pr), size=(pr * 2, pr * 2))
        draw_person(px_, py_, pr * 0.85, WHITE)

        # ---- title + tagline ----
        self._title_line("COLOR", cx, 605, 42, [CYAN, PINK, YELLOW, CYAN, PINK], s, ox, oy)
        self._title_line("SWITCH", cx, 563, 46, [WHITE] * 6, s, ox, oy)
        t.draw(TAGLINE, ox + cx * s, oy + 538 * s, 12 * s, (0.6, 0.8, 1, 1), True)

        # ---- compact stats row ----
        stat_txt = "BEST %d   \u2022   LAST %d   \u2022   GAMES %d" % (best, last, games)
        t.draw(stat_txt, ox + cx * s, oy + 512 * s, 11 * s, GREY, True)

        # ---- hero row: wheel + PLAY (left) / leaderboard panel (right) ----
        rx, ry, rr, rw = ox + 118 * s, oy + 430 * s, 55 * s, 22 * s
        Color(1, 1, 1, 0.06)
        Line(circle=(rx, ry, rr, 0, 360), width=rw * 1.6)
        draw_mini_ring(rx, ry, rr, rw, self.angle)
        Color(1, 1, 1, 1)
        Ellipse(pos=(rx - 6 * s, ry - 6 * s), size=(12 * s, 12 * s))

        pw, ph = 220 * s, 56 * s
        px0, py0 = ox + 10 * s, oy + 330 * s
        self.play_rect = (px0, py0, pw, ph)
        k = 1 + 0.02 * math.sin(self.pulse * 4)
        x = px0 - pw * (k - 1) / 2
        y = py0 - ph * (k - 1) / 2
        w, h = pw * k, ph * k
        Color(0.85, 0.45, 0.05, 1)
        RoundedRectangle(pos=(x, y - 4 * s), size=(w, h), radius=[h / 2])
        Color(*YELLOW)
        RoundedRectangle(pos=(x, y), size=(w, h), radius=[h / 2])
        Color(1, 0.95, 0.5, 0.35)
        RoundedRectangle(pos=(x + h * 0.3, y + h * 0.56), size=(w - h * 0.6, h * 0.26),
                         radius=[h * 0.13])
        draw_play_triangle(x + w * 0.26, y + h / 2, h * 0.19, DARK_TEXT)
        t.draw("PLAY", x + w * 0.58, y + h / 2, 26 * s, DARK_TEXT, True)

        # ---- leaderboard panel ----
        lx, ly, lw, lh = R(240, 300, 150, 210)
        glow_panel(lx, ly, lw, lh, GOLD, s, 14)
        draw_trophy(lx + 18 * s, ly + lh - 18 * s, 10 * s, GOLD)
        t.draw("LEADERBOARD", lx + 32 * s, ly + lh - 18 * s, 11.5 * s, WHITE, True, "left")

        row_h = 27 * s
        row_y = ly + lh - 38 * s
        if leaderboard_rows:
            for i, row in enumerate(leaderboard_rows[:5]):
                mcolor = MEDAL_COLORS[i] if i < 3 else (0.3, 0.32, 0.4, 1)
                draw_medal(lx + 16 * s, row_y - row_h * 0.4, 8 * s, mcolor, str(i + 1))
                t.draw(str(i + 1), lx + 16 * s, row_y - row_h * 0.4, 9 * s,
                       (0.04, 0.06, 0.1, 1), True)
                name = row.get("name", "Player")
                if len(name) > 9:
                    name = name[:8] + "\u2026"
                t.draw(name, lx + 30 * s, row_y - row_h * 0.3, 10 * s, WHITE, True, "left")
                t.draw(str(row.get("score", 0)), lx + lw - 12 * s, row_y - row_h * 0.3,
                       10 * s, YELLOW, True, "right")
                row_y -= row_h
        else:
            t.draw("Loading\u2026", lx + lw / 2, ly + lh / 2, 11 * s, GREY, True)

        vx, vy, vw, vh = lx + 6 * s, ly + 6 * s, lw - 12 * s, 20 * s
        self.leaderboard_rect = (vx, vy, vw, vh)
        Color(*GOLD)
        RoundedRectangle(pos=(vx, vy), size=(vw, vh), radius=[vh / 2])
        t.draw("VIEW ALL", vx + vw / 2, vy + vh / 2, 9.5 * s, (0.04, 0.06, 0.1, 1), True)

        # ---- quick actions header ----
        draw_bolt(ox + 20 * s, oy + 282 * s, 8 * s, YELLOW)
        t.draw("QUICK ACTIONS", ox + 34 * s, oy + 278 * s, 13 * s, WHITE, True, "left")

        # ---- quick actions grid (2 rows x 3 cols) ----
        tiles_row2 = [
            (CYAN, "ring", "MATCH", "THE COLOR", None),
            (YELLOW, "bolt", "AVOID", "THE OTHERS", None),
            (PINK, "hstar", "GET A HIGHER", "SCORE", None),
        ]
        tiles_row1 = [
            (GOLD, "trophy", "LEADERBOARD", "", "leaderboard"),
            (GREEN, "gift", "DAILY", "REWARD", "daily_reward"),
            (PURPLE, "diamond", "SHOP", "", "store"),
        ]

        col_w, gap = 124 * s, 8 * s
        row1_y = oy + 190 * s
        row2_y = oy + 118 * s
        row_h2 = 64 * s

        self._action_rects = {}
        for row_y2, tiles in ((row1_y, tiles_row1), (row2_y, tiles_row2)):
            xcur = ox + 10 * s
            for color, icon, l1, l2, action in tiles:
                glow_panel(xcur, row_y2, col_w, row_h2, color, s, 12)
                icx, icy = xcur + col_w * 0.22, row_y2 + row_h2 * 0.5
                if icon == "trophy":
                    draw_trophy(icx, icy, row_h2 * 0.20, color)
                elif icon == "gift":
                    draw_gift(icx, icy, row_h2 * 0.20, color)
                elif icon == "diamond":
                    draw_diamond(icx, icy, row_h2 * 0.20, color)
                elif icon == "ring":
                    draw_mini_ring(icx, icy, row_h2 * 0.18, row_h2 * 0.08)
                elif icon == "bolt":
                    draw_bolt(icx, icy, row_h2 * 0.22, color)
                else:
                    draw_star(icx, icy, row_h2 * 0.22, color)
                tx = xcur + col_w * 0.40
                if l2:
                    t.draw(l1, tx, row_y2 + row_h2 * 0.62, 9 * s, WHITE, True, "left")
                    t.draw(l2, tx, row_y2 + row_h2 * 0.30, 9 * s, GREY, True, "left")
                else:
                    t.draw(l1, tx, row_y2 + row_h2 * 0.5, 10.5 * s, WHITE, True, "left")
                if action:
                    self._action_rects[action] = (xcur, row_y2, col_w, row_h2)
                xcur += col_w + gap

        # ---- remove ads banner ----
        if not ads_removed:
            bx, by, bw, bh = R(10, 15, 380, 82)
            Color(0.55, 0.15, 0.55, 1)
            RoundedRectangle(pos=(bx, by), size=(bw, bh), radius=[14 * s])
            Color(0.75, 0.25, 0.65, 1)
            RoundedRectangle(pos=(bx, by + bh * 0.45), size=(bw, bh * 0.55),
                             radius=[14 * s, 14 * s, 0, 0])
            draw_chest(bx + 40 * s, by + bh * 0.5, 20 * s, (0.95, 0.85, 0.3, 1))
            t.draw("Remove Ads", bx + 80 * s, by + bh * 0.68, 15 * s, WHITE, True, "left")
            t.draw("Enjoy the game without interruptions!", bx + 80 * s,
                   by + bh * 0.35, 10.5 * s, (0.9, 0.85, 0.95, 1), False, "left")
            gow, goh = 60 * s, bh * 0.55
            gox, goy = bx + bw - gow - 14 * s, by + (bh - goh) / 2
            self.remove_ads_rect = (gox, goy, gow, goh)
            Color(*PINK)
            RoundedRectangle(pos=(gox, goy), size=(gow, goh), radius=[goh / 2])
            t.draw("GO", gox + gow / 2, goy + goh / 2, 15 * s, WHITE, True)
        else:
            self.remove_ads_rect = None

    # ==========================================================
    # LANDSCAPE (simplified adaptation)
    # ==========================================================
    def _draw_landscape(self, s, ox, oy, best, last, games, coins, ads_removed):
        W, H = Window.size
        t = self.t
        cx = 350

        def R(x, y, w, h):
            return (ox + x * s, oy + y * s, w * s, h * s)

        draw_background(W, H)

        x, y, w, h = R(60, 362, 158, 26)
        glow_panel(x, y, w, h, CYAN, s, 10)
        tw = t.draw("POWER BY : ", x + 10 * s, y + h / 2, 11 * s, WHITE, True, "left")
        t.draw(CREDIT, x + 10 * s + tw, y + h / 2, 12 * s, YELLOW, True, "left")

        x, y, w, h = R(60, 330, 110, 26)
        glow_panel(x, y, w, h, GOLD, s, 10)
        _draw_coin_icon(x + 16 * s, y + h / 2, 8 * s)
        t.draw(str(coins), x + 32 * s, y + h / 2, 13 * s, WHITE, True, "left")

        self._title_line("COLOR", cx, 352, 40, [CYAN, PINK, YELLOW, CYAN, PINK], s, ox, oy)
        self._title_line("SWITCH", cx, 308, 46, [WHITE] * 6, s, ox, oy)
        t.draw(TAGLINE, ox + cx * s, oy + 272 * s, 13 * s, (0.6, 0.8, 1, 1), True)

        rx, ry, rr, rw = ox + 350 * s, oy + 196 * s, 38 * s, 20 * s
        Color(1, 1, 1, 0.06)
        Line(circle=(rx, ry, rr, 0, 360), width=rw * 1.6)
        draw_mini_ring(rx, ry, rr, rw, self.angle)
        Color(1, 1, 1, 1)
        Ellipse(pos=(rx - 6 * s, ry - 6 * s), size=(12 * s, 12 * s))

        data = [("BEST SCORE", best, CYAN, "crown"),
                ("LAST SCORE", last, YELLOW, "star"),
                ("GAMES PLAYED", games, PURPLE, "ring")]
        stats = [(48, 300, 132, 54), (44, 178, 168, 62), (488, 178, 168, 62)]
        for (label, value, color, icon), rect in zip(data, stats):
            x, y, w, h = R(*rect)
            glow_panel(x, y, w, h, color, s)
            ix, iy = x + h * 0.5, y + h * 0.5
            if icon == "crown":
                draw_crown(ix, iy, h * 0.24, color)
            elif icon == "star":
                draw_star(ix, iy, h * 0.30, color)
            else:
                draw_mini_ring(ix, iy, h * 0.20, h * 0.10, self.angle)
            tx = x + h + (w - h) / 2 - 2 * s
            t.draw(label, tx, y + h * 0.72, 11 * s, WHITE, True)
            t.draw(str(value), tx, y + h * 0.35, 26 * s, color, True)

        pw, ph = 255 * s, 54 * s
        px0, py0 = ox + 98 * s, oy + 18 * s
        self.play_rect = (px0, py0, pw, ph)
        k = 1 + 0.025 * math.sin(self.pulse * 4)
        x = px0 - pw * (k - 1) / 2
        y = py0 - ph * (k - 1) / 2
        w, h = pw * k, ph * k
        Color(0.85, 0.45, 0.05, 1)
        RoundedRectangle(pos=(x, y - 5 * s), size=(w, h), radius=[h / 2])
        Color(*YELLOW)
        RoundedRectangle(pos=(x, y), size=(w, h), radius=[h / 2])
        Color(1, 0.95, 0.5, 0.35)
        RoundedRectangle(pos=(x + h * 0.3, y + h * 0.58), size=(w - h * 0.6, h * 0.28),
                         radius=[h * 0.14])
        draw_play_triangle(x + w * 0.27, y + h / 2, h * 0.2, DARK_TEXT)
        t.draw("PLAY", x + w * 0.58, y + h / 2, 30 * s, DARK_TEXT, True)

        info = [(GOLD, "trophy", "LEADER", "BOARD", "leaderboard"),
                (GREEN, "gift", "DAILY", "REWARD", "daily_reward"),
                (PURPLE, "diamond", "SHOP", "", "store")]
        chips = [(370, 18, 108, 42), (490, 18, 108, 42), (610, 18, 78, 42)]
        self._action_rects = {}
        for (color, icon, l1, l2, action), rect in zip(info, chips):
            x, y, w, h = R(*rect)
            glow_panel(x, y, w, h, color, s, 12)
            ix, iy = x + h * 0.5, y + h * 0.5
            if icon == "trophy":
                draw_trophy(ix, iy, h * 0.22, color)
            elif icon == "gift":
                draw_gift(ix, iy, h * 0.20, color)
            else:
                draw_diamond(ix, iy, h * 0.20, color)
            tx = x + h * 0.95
            if l2:
                t.draw(l1, tx, y + h * 0.65, 10 * s, WHITE, True, "left")
                t.draw(l2, tx, y + h * 0.33, 10 * s, GREY, True, "left")
            else:
                t.draw(l1, tx, y + h * 0.5, 11 * s, WHITE, True, "left")
            self._action_rects[action] = (x, y, w, h)

        gx, gy, gr = ox + 662 * s, oy + 366 * s, 17 * s
        self.gear_rect = (gx - gr * 1.4, gy - gr * 1.4, gr * 2.8, gr * 2.8)
        Color(*GREEN)
        Ellipse(pos=(gx - gr * 1.15, gy - gr * 1.15), size=(gr * 2.3, gr * 2.3))
        draw_gear(gx, gy, gr * 0.75, WHITE)

        sx, sy, sr = ox + 622 * s, oy + 366 * s, 17 * s
        self.store_rect = (sx - sr * 1.4, sy - sr * 1.4, sr * 2.8, sr * 2.8)
        Color(*GOLD)
        Ellipse(pos=(sx - sr * 1.15, sy - sr * 1.15), size=(sr * 2.3, sr * 2.3))
        _draw_shop_icon(sx, sy, sr * 0.85, (0.10, 0.08, 0.25, 1))

        prx, pry, prr = ox + 582 * s, oy + 366 * s, 17 * s
        self.profile_rect = (prx - prr * 1.4, pry - prr * 1.4, prr * 2.8, prr * 2.8)
        Color(*CYAN)
        Ellipse(pos=(prx - prr * 1.15, pry - prr * 1.15), size=(prr * 2.3, prr * 2.3))
        draw_person(prx, pry, prr * 0.85, WHITE)

        self.leaderboard_rect = self._action_rects.get("leaderboard")
        self.daily_reward_rect = self._action_rects.get("daily_reward")
        self.remove_ads_rect = None
        self.ads_badge_rect = None

    # --------------------------------------------------------
    @staticmethod
    def _inside(rect, x, y):
        if not rect or x is None or y is None:
            return False
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def hit(self, x, y):
        if self._inside(self.gear_rect, x, y):
            return "settings"
        if self._inside(self.profile_rect, x, y):
            return "profile"
        if self._inside(self.ads_badge_rect, x, y):
            return "settings"
        if self._inside(self.remove_ads_rect, x, y):
            return "remove_ads"
        if self._inside(getattr(self, "leaderboard_rect", None), x, y):
            return "leaderboard"
        for action, rect in getattr(self, "_action_rects", {}).items():
            if self._inside(rect, x, y):
                return action
        if self._inside(self.store_rect, x, y):
            return "store"
        if self._inside(self.play_rect, x, y):
            return "play"
        return None