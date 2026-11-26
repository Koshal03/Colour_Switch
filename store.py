"""
Coins + the Store screen for the Colour Switch game.

  - Players earn coins equal to the score reached each real game (not
    counted twice if they use a continue).
  - Coins buy ball "skins": cosmetic overlays drawn on top of the ball.
    The ball's FILL colour always stays one of the 4 gameplay colours
    (that's how colour-matching still works) -- a skin only adds a
    decoration on top, so buying a skin never changes how the game plays.
"""

import math

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle

from ui_helpers import (CYAN, PINK, YELLOW, PURPLE, GREEN, WHITE, GREY,
                        draw_background, glow_panel, draw_back_arrow,
                        draw_star)
from effects import draw_glow

GOLD = (1.0, 0.78, 0.20, 1)


# ==============================================================
# SKINS
# ==============================================================
# Each skin draws the WHOLE ball (base colour + any decoration), so
# main.py just calls draw_ball(skin_id, ...) instead of a plain Ellipse.
# `color` is always the current gameplay colour (COLORS[ball_color_idx]);
# `t` is a continuously increasing clock used for animated skins.

def _base_circle(cx, cy, r, color):
    Color(*color)
    Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))


def skin_classic(cx, cy, r, color, s, t):
    _base_circle(cx, cy, r, color)


def skin_glow(cx, cy, r, color, s, t):
    draw_glow(cx, cy, r, color, layers=5, strength=0.09)
    _base_circle(cx, cy, r, color)


def skin_halo_ring(cx, cy, r, color, s, t):
    _base_circle(cx, cy, r, color)
    Color(1, 1, 1, 0.9)
    Line(circle=(cx, cy, r + 4 * s), width=2 * s)
    Color(1, 1, 1, 0.35)
    Line(circle=(cx, cy, r + 9 * s), width=1.4 * s)


def skin_striped(cx, cy, r, color, s, t):
    _base_circle(cx, cy, r, color)
    Color(1, 1, 1, 0.55)
    Line(points=[cx - r * 0.65, cy - r * 0.1, cx + r * 0.65, cy + r * 0.55],
         width=max(2, r * 0.28), cap='round')


def skin_star(cx, cy, r, color, s, t):
    _base_circle(cx, cy, r, color)
    draw_star(cx, cy, r * 0.55, WHITE)


def skin_gold(cx, cy, r, color, s, t):
    _base_circle(cx, cy, r, color)
    Color(*GOLD)
    Line(circle=(cx, cy, r + 3 * s), width=2.4 * s)
    for i in range(5):
        a = t * 2 + i * (math.tau / 5)
        px = cx + math.cos(a) * (r + 14 * s)
        py = cy + math.sin(a) * (r + 14 * s)
        Color(*GOLD)
        Ellipse(pos=(px - 2 * s, py - 2 * s), size=(4 * s, 4 * s))


def skin_rainbow(cx, cy, r, color, s, t):
    rainbow = [PINK, YELLOW, CYAN, PURPLE, GREEN]
    for i in range(5):
        a0 = t * 90 + i * 72
        Color(*rainbow[i])
        Line(circle=(cx, cy, r + 6 * s, a0, a0 + 60), width=2.2 * s)
    _base_circle(cx, cy, r, color)


SKINS = [
    {"id": "classic", "name": "Classic",     "price": 0,   "draw": skin_classic,
     "desc": "The original look."},
    {"id": "glow",    "name": "Neon Glow",   "price": 60,  "draw": skin_glow,
     "desc": "A brighter halo around the ball."},
    {"id": "halo",    "name": "Halo Ring",   "price": 120, "draw": skin_halo_ring,
     "desc": "A crisp white ring, Saturn-style."},
    {"id": "striped", "name": "Streak",      "price": 120, "draw": skin_striped,
     "desc": "A bold diagonal stripe."},
    {"id": "star",    "name": "Star Ball",   "price": 150, "draw": skin_star,
     "desc": "A little star riding along."},
    {"id": "gold",    "name": "Gold Orbit",  "price": 220, "draw": skin_gold,
     "desc": "Gold trim with orbiting sparks."},
    {"id": "rainbow", "name": "Rainbow Ring","price": 260, "draw": skin_rainbow,
     "desc": "A spinning rainbow border."},
]

_SKIN_BY_ID = {s["id"]: s for s in SKINS}


def draw_ball(skin_id, cx, cy, r, color, s, t):
    skin = _SKIN_BY_ID.get(skin_id, _SKIN_BY_ID["classic"])
    skin["draw"](cx, cy, r, color, s, t)


# ==============================================================
# WALLET (coins + ownership, saved on the phone)
# ==============================================================
class Wallet:

    def __init__(self, store):
        self.store = store
        self.coins = 0
        self.owned = {"classic"}
        self.selected = "classic"
        self._load()

    def _load(self):
        try:
            if self.store.exists("wallet"):
                data = self.store.get("wallet")
                self.coins = int(data.get("coins", 0))
                owned = data.get("owned", ["classic"])
                self.owned = set(owned) | {"classic"}
                self.selected = data.get("selected", "classic")
        except Exception:
            pass

    def _save(self):
        try:
            self.store.put("wallet", coins=self.coins,
                           owned=list(self.owned), selected=self.selected)
        except Exception:
            pass

    def add_coins(self, amount):
        if amount <= 0:
            return
        self.coins += amount
        self._save()

    def owns(self, skin_id):
        return skin_id in self.owned

    def buy(self, skin_id):
        skin = _SKIN_BY_ID.get(skin_id)
        if not skin or self.owns(skin_id) or self.coins < skin["price"]:
            return False
        self.coins -= skin["price"]
        self.owned.add(skin_id)
        self._save()
        return True

    def select(self, skin_id):
        if self.owns(skin_id):
            self.selected = skin_id
            self._save()
            return True
        return False


# ==============================================================
# STORE SCREEN
# ==============================================================
class StoreScreen:
    DW, DH = 400, 700
    PER_PAGE = 3

    def __init__(self, texts, wallet):
        self.t = texts
        self.wallet = wallet
        self.page = 0
        self.rects = {}
        self.card_rects = []   # [(skin_id, rect, kind)] kind: buy/select/equipped
        self.message = ""
        self.msg_until = 0
        self.anim_t = 0

    def update(self, dt):
        self.anim_t += dt

    def _toast(self, text):
        self.message = text
        self.msg_until = Clock.get_time() + 2

    @property
    def max_page(self):
        return max(0, (len(SKINS) - 1) // self.PER_PAGE)

    def draw(self):
        W, H = Window.size
        s = min(W / self.DW, H / self.DH)
        ox = (W - self.DW * s) / 2
        oy = (H - self.DH * s) / 2
        t = self.t

        def R(x, y, w, h):
            return (ox + x * s, oy + y * s, w * s, h * s)

        draw_background(W, H)

        # header
        bx, by, br = ox + 40 * s, oy + 640 * s, 22 * s
        self.rects["back"] = (bx - br * 1.3, by - br * 1.3, br * 2.6, br * 2.6)
        Color(1, 1, 1, 0.15)
        Ellipse(pos=(bx - br, by - br), size=(br * 2, br * 2))
        draw_back_arrow(bx, by, br * 0.5, WHITE)
        t.draw("STORE", ox + 215 * s, oy + 640 * s, 32 * s, WHITE, True)

        # coin balance chip + "get more coins" button
        cw, ch = R(250, 605, 110, 34)[2], 34 * s
        cx0, cy0 = ox + 250 * s, oy + 605 * s
        glow_panel(cx0, cy0, cw, ch, GOLD, s, 10)
        Color(*GOLD)
        Ellipse(pos=(cx0 + 10 * s, cy0 + ch / 2 - 8 * s), size=(16 * s, 16 * s))
        t.draw(str(self.wallet.coins), cx0 + 36 * s, cy0 + ch / 2, 16 * s,
               WHITE, True, "left")

        gx, gy, gr = cx0 + cw + 22 * s, cy0 + ch / 2, 17 * s
        self.rects["get_coins"] = (gx - gr * 1.3, gy - gr * 1.3, gr * 2.6, gr * 2.6)
        Color(*GREEN)
        Ellipse(pos=(gx - gr, gy - gr), size=(gr * 2, gr * 2))
        t.draw("+", gx, gy, 22 * s, (0.04, 0.06, 0.1, 1), True)

        # skin cards for the current page
        self.card_rects = []
        start = self.page * self.PER_PAGE
        page_skins = SKINS[start:start + self.PER_PAGE]
        card_y = 540
        for skin in page_skins:
            rect = R(30, card_y - 150, 340, 140)
            x, yy, w, h = rect
            owned = self.wallet.owns(skin["id"])
            selected = self.wallet.selected == skin["id"]
            color = GREEN if selected else (GOLD if owned else CYAN)
            glow_panel(x, yy, w, h, color, s, 14)

            ball_cx, ball_cy = x + 55 * s, yy + h / 2
            draw_ball(skin["id"], ball_cx, ball_cy, 26 * s,
                     PINK, s, self.anim_t)

            tx = x + 105 * s
            t.draw(skin["name"], tx, yy + h - 30 * s, 19 * s, WHITE, True, "left")
            t.draw(skin["desc"], tx, yy + h - 55 * s, 12 * s, GREY, False, "left")

            bw, bh = 100 * s, 36 * s
            bxp, byp = x + w - bw - 16 * s, yy + 16 * s
            if selected:
                Color(*GREEN)
                RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
                t.draw("EQUIPPED", bxp + bw / 2, byp + bh / 2, 12 * s,
                       (0.04, 0.06, 0.1, 1), True)
                self.card_rects.append((skin["id"], (bxp, byp, bw, bh), "none"))
            elif owned:
                Color(*CYAN)
                RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
                t.draw("SELECT", bxp + bw / 2, byp + bh / 2, 13 * s,
                       (0.04, 0.06, 0.1, 1), True)
                self.card_rects.append((skin["id"], (bxp, byp, bw, bh), "select"))
            else:
                afford = self.wallet.coins >= skin["price"]
                Color(*(GOLD if afford else (0.35, 0.36, 0.4, 1)))
                RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
                t.draw(str(skin["price"]) + " COINS", bxp + bw / 2, byp + bh / 2,
                       11.5 * s, (0.04, 0.06, 0.1, 1), True)
                self.card_rects.append((skin["id"], (bxp, byp, bw, bh), "buy"))

            card_y -= 155

        # pagination
        if self.max_page > 0:
            px, py = ox + 60 * s, oy + 60 * s
            self.rects["prev"] = (px - 24 * s, py - 24 * s, 48 * s, 48 * s)
            Color(1, 1, 1, 0.15 if self.page > 0 else 0.05)
            Ellipse(pos=(px - 20 * s, py - 20 * s), size=(40 * s, 40 * s))
            t.draw("<", px, py, 20 * s, WHITE if self.page > 0 else GREY, True)

            nx, ny = ox + 340 * s, oy + 60 * s
            self.rects["next"] = (nx - 24 * s, ny - 24 * s, 48 * s, 48 * s)
            more = self.page < self.max_page
            Color(1, 1, 1, 0.15 if more else 0.05)
            Ellipse(pos=(nx - 20 * s, ny - 20 * s), size=(40 * s, 40 * s))
            t.draw(">", nx, ny, 20 * s, WHITE if more else GREY, True)

            t.draw("PAGE %d / %d" % (self.page + 1, self.max_page + 1),
                   ox + 200 * s, oy + 60 * s, 13 * s, GREY, True)

        if Clock.get_time() < self.msg_until:
            t.draw(self.message, ox + 200 * s, oy + 32 * s, 14 * s, CYAN, True)

    @staticmethod
    def _inside(rect, x, y):
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def handle_touch(self, x, y):
        """Returns "back" to leave the store, "get_coins" to open the coin
        shop, else None."""
        if self._inside(self.rects.get("back", (0, 0, 0, 0)), x, y):
            return "back"
        if self._inside(self.rects.get("get_coins", (0, 0, 0, 0)), x, y):
            return "get_coins"

        if "prev" in self.rects and self._inside(self.rects["prev"], x, y):
            self.page = max(0, self.page - 1)
            return None
        if "next" in self.rects and self._inside(self.rects["next"], x, y):
            self.page = min(self.max_page, self.page + 1)
            return None

        for skin_id, rect, kind in self.card_rects:
            if self._inside(rect, x, y):
                if kind == "buy":
                    if self.wallet.buy(skin_id):
                        self.wallet.select(skin_id)
                        self._toast("Purchased and equipped!")
                    else:
                        self._toast("Not enough coins")
                elif kind == "select":
                    self.wallet.select(skin_id)
                    self._toast("Equipped!")
                return None
        return None