"""
Live leaderboard for the Colour Switch game, via Google Play Games
Services (see java_src/.../PlayGamesBridge.java).

Play Games sign-in doubles as this game's "Login with Google" -- there
is no separate Google Sign-In integration, since Play Games sign-in
already authenticates the player's Google account and showing a second,
different Google login on top of it would just be redundant.

Off Android (desktop testing) this simulates a small fixed leaderboard
and an instant sign-in, so the dashboard panel and the full leaderboard
screen can be tested without a device, a Play Console listing, or a
real Play Games Services setup.

IMPORTANT: I have not been able to run the real Play Games Services
flow from this environment -- no device, no Play Console listing to
test against. Treat the first real sign-in/leaderboard test on a
device as a genuine test pass, not a formality.
"""

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, RoundedRectangle

from ui_helpers import (CYAN, PINK, YELLOW, GREEN, WHITE, GREY,
                        draw_background, glow_panel, draw_back_arrow,
                        draw_trophy, draw_medal, draw_person)

GOLD = (1.0, 0.78, 0.20, 1)
MEDAL_COLORS = [GOLD, (0.75, 0.78, 0.82, 1), (0.80, 0.50, 0.25, 1)]

IS_ANDROID = True
try:
    from jnius import autoclass
    _PythonActivity = autoclass("org.kivy.android.PythonActivity")
    _PlayGamesBridge = autoclass("org.koshal.colorswitch.PlayGamesBridge")
    _activity = _PythonActivity.mActivity
except Exception:
    IS_ANDROID = False

_DEMO_SCORES = [
    {"name": "NeoPlayer", "score": 248},
    {"name": "PixelMaster", "score": 219},
    {"name": "ColorKing", "score": 201},
    {"name": "SwiftWinner", "score": 168},
    {"name": "RainbowStar", "score": 142},
]


# ==============================================================
# MANAGER
# ==============================================================
class LeaderboardManager:
    """Call update(dt) once per frame from the main game loop."""

    def __init__(self):
        self.signed_in = False
        self.player_name = ""
        self.top_scores = []          # [{"name":.., "score":..}, ...]
        self.loading = False
        self._sim_stage = None        # "signin" / "load", desktop only
        self._sim_timer = 0

        if IS_ANDROID:
            try:
                _PlayGamesBridge.init(_activity)
            except Exception:
                pass

    def update(self, dt):
        if not IS_ANDROID:
            if self._sim_stage and self._sim_timer > 0:
                self._sim_timer -= dt
                if self._sim_timer <= 0:
                    if self._sim_stage == "signin":
                        self.signed_in = True
                        self.player_name = "You"
                    elif self._sim_stage == "load":
                        self.top_scores = list(_DEMO_SCORES)
                        self.loading = False
                    self._sim_stage = None
            return

        try:
            self.signed_in = bool(_PlayGamesBridge.isSignedIn())
            if self.signed_in and not self.player_name:
                name = _PlayGamesBridge.getPlayerName()
                if name:
                    self.player_name = name
        except Exception:
            pass

        if self.loading:
            try:
                result = _PlayGamesBridge.pollTopScoresResult()
            except Exception:
                result = ""
            if result is not None:
                self.top_scores = self._parse(result)
                self.loading = False

    @staticmethod
    def _parse(encoded):
        rows = []
        if not encoded:
            return rows
        for entry in encoded.split(";"):
            if "|" not in entry:
                continue
            name, _, score = entry.partition("|")
            try:
                rows.append({"name": name, "score": int(score)})
            except ValueError:
                continue
        rows.sort(key=lambda r: r["score"], reverse=True)
        return rows

    def sign_in(self):
        if self.signed_in:
            return
        if not IS_ANDROID:
            self._sim_stage = "signin"
            self._sim_timer = 0.8
            return
        try:
            _PlayGamesBridge.signIn(_activity)
        except Exception:
            pass

    def refresh_top_scores(self):
        if self.loading:
            return
        self.loading = True
        if not IS_ANDROID:
            self._sim_stage = "load"
            self._sim_timer = 0.6
            return
        try:
            _PlayGamesBridge.loadTopScores(_activity)
        except Exception:
            self.loading = False

    def submit_score(self, score):
        if score <= 0 or not IS_ANDROID or not self.signed_in:
            return
        try:
            _PlayGamesBridge.submitScore(_activity, int(score))
        except Exception:
            pass

    def open_native_leaderboard(self):
        """Returns True if Google's own leaderboard screen was launched;
        False if the caller should show its own screen instead (desktop,
        or not signed in yet)."""
        if not IS_ANDROID or not self.signed_in:
            return False
        try:
            _PlayGamesBridge.showLeaderboardUI(_activity)
            return True
        except Exception:
            return False


# ==============================================================
# FULL LEADERBOARD SCREEN (desktop fallback / pre-sign-in prompt)
# ==============================================================
class LeaderboardScreen:
    DW, DH = 400, 700

    def __init__(self, texts, manager):
        self.t = texts
        self.manager = manager
        self.rects = {}
        self._entered = False

    def on_enter(self):
        if not self.manager.signed_in:
            return
        self.manager.refresh_top_scores()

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
        t.draw("LEADERBOARD", ox + 220 * s, oy + 640 * s, 26 * s, WHITE, True)

        if not self.manager.signed_in:
            cx, cy = ox + 200 * s, oy + 420 * s
            draw_trophy(cx, cy + 40 * s, 30 * s, GOLD)
            t.draw("Sign in to see the live leaderboard", cx, cy - 10 * s,
                   14 * s, GREY, True)

            bw, bh = 220 * s, 56 * s
            bxp, byp = cx - bw / 2, cy - 80 * s
            self.rects["signin"] = (bxp, byp, bw, bh)
            Color(*CYAN)
            RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
            draw_person(bxp + 34 * s, byp + bh / 2, 12 * s, (0.04, 0.06, 0.1, 1))
            t.draw("Sign in with Google", bxp + bw / 2 + 14 * s, byp + bh / 2,
                   15 * s, (0.04, 0.06, 0.1, 1), True)
            return

        self.rects["signin"] = None

        panel_x, panel_y, panel_w, panel_h = ox + 20 * s, oy + 90 * s, 360 * s, 540 * s
        glow_panel(panel_x, panel_y, panel_w, panel_h, GOLD, s, 16)

        if self.manager.loading and not self.manager.top_scores:
            t.draw("Loading\u2026", panel_x + panel_w / 2, panel_y + panel_h / 2,
                   14 * s, GREY, True)
        elif not self.manager.top_scores:
            t.draw("No scores yet -- be the first!", panel_x + panel_w / 2,
                   panel_y + panel_h / 2, 13 * s, GREY, True)
        else:
            row_h = 46 * s
            row_y = panel_y + panel_h - 20 * s
            for i, row in enumerate(self.manager.top_scores[:10]):
                mcolor = MEDAL_COLORS[i] if i < 3 else (0.3, 0.32, 0.4, 1)
                draw_medal(panel_x + 30 * s, row_y - row_h * 0.5, 14 * s, mcolor, str(i + 1))
                t.draw(str(i + 1), panel_x + 30 * s, row_y - row_h * 0.5, 13 * s,
                       (0.04, 0.06, 0.1, 1), True)
                name = row.get("name", "Player")
                if len(name) > 16:
                    name = name[:15] + "\u2026"
                t.draw(name, panel_x + 55 * s, row_y - row_h * 0.5, 14 * s,
                       WHITE, True, "left")
                t.draw(str(row.get("score", 0)), panel_x + panel_w - 20 * s,
                       row_y - row_h * 0.5, 15 * s, YELLOW, True, "right")
                row_y -= row_h

        bw, bh = 140 * s, 40 * s
        bxp = ox + 200 * s - bw / 2
        byp = oy + 40 * s
        self.rects["refresh"] = (bxp, byp, bw, bh)
        Color(*GREEN)
        RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
        t.draw("REFRESH", bxp + bw / 2, byp + bh / 2, 13 * s, (0.04, 0.06, 0.1, 1), True)

        if not IS_ANDROID:
            t.draw("(demo data -- connect a real device for live scores)",
                   ox + 200 * s, oy + 15 * s, 10 * s, GREY)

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
        if self._inside(self.rects.get("signin"), x, y):
            self.manager.sign_in()
        if self._inside(self.rects.get("refresh"), x, y):
            self.manager.refresh_top_scores()
        return None
