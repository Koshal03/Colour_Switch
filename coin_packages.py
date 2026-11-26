"""
Create your coin packages here. This is the single source of truth for
what real-money coin packs exist in the game, and also draws the "Get
Coins" screen where the player buys them.

IMPORTANT: the prices below (price_label) are DISPLAY ONLY, shown before
Google's real price has loaded or if it fails to load. The price a
player is actually charged is whatever you set for each product under
Play Console > Monetize > Products > In-app products -- set the exact
same amounts there (10 / 40 / 70 / 299) so what the player sees here
matches what they're charged. Store currency/locale conversions (e.g. for
players outside India) are handled by Play Console automatically.

Each "product_id" below must exactly match the Product ID you create for
that pack on Play Console -- these are not invented locally, Google will
reject a purchase for a product ID that doesn't exist there.
"""

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle

from ui_helpers import (CYAN, PINK, YELLOW, GREEN, WHITE, GREY,
                        draw_background, glow_panel, draw_back_arrow)

GOLD = (1.0, 0.78, 0.20, 1)

# ============ YOUR COIN PACKAGES -- EDIT HERE ============
COIN_PACKAGES = [
    {"product_id": "coins_100",  "coins": 100,  "price_label": "\u20b970",
     "badge": None},
    {"product_id": "coins_500",  "coins": 500,  "price_label": "\u20b9120",
     "badge": None},
    {"product_id": "coins_1000", "coins": 1000, "price_label": "\u20b9450",
     "badge": "POPULAR"},
    {"product_id": "coins_5000", "coins": 5000, "price_label": "\u20b91999",
     "badge": "BEST VALUE"},
]
# ==========================================================

_BY_PRODUCT_ID = {p["product_id"]: p for p in COIN_PACKAGES}


def coins_for_product(product_id):
    """How many coins a given product ID grants, or 0 if unknown."""
    pack = _BY_PRODUCT_ID.get(product_id)
    return pack["coins"] if pack else 0


def _draw_coin_icon(cx, cy, r):
    Color(*GOLD)
    Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
    Color(0.55, 0.36, 0.02, 1)
    Line(circle=(cx, cy, r * 0.68), width=max(1, r * 0.16))


# ==============================================================
# "GET COINS" SCREEN
# ==============================================================
class CoinShopScreen:
    DW, DH = 400, 700

    def __init__(self, texts, wallet, iap):
        self.t = texts
        self.wallet = wallet
        self.iap = iap          # IAPManager, from iap.py
        self.rects = {}
        self.buying_id = None   # product_id currently mid-purchase, or None
        self.message = ""
        self.msg_until = 0

    def _toast(self, text):
        self.message = text
        self.msg_until = Clock.get_time() + 2.5

    def draw(self):
        W, H = Window.size
        s = min(W / self.DW, H / self.DH)
        ox = (W - self.DW * s) / 2
        oy = (H - self.DH * s) / 2
        t = self.t

        def R(x, y, w, h):
            return (ox + x * s, oy + y * s, w * s, h * s)

        draw_background(W, H)

        bx, by, br = ox + 40 * s, oy + 640 * s, 22 * s
        self.rects["back"] = (bx - br * 1.3, by - br * 1.3, br * 2.6, br * 2.6)
        Color(1, 1, 1, 0.15)
        Ellipse(pos=(bx - br, by - br), size=(br * 2, br * 2))
        draw_back_arrow(bx, by, br * 0.5, WHITE)
        t.draw("GET COINS", ox + 225 * s, oy + 640 * s, 30 * s, WHITE, True)

        cw = 120 * s
        cx0, cy0 = ox + (self.DW - 150) * s, oy + 605 * s
        ch = 34 * s
        glow_panel(cx0, cy0, cw, ch, GOLD, s, 10)
        _draw_coin_icon(cx0 + 16 * s, cy0 + ch / 2, 8 * s)
        t.draw(str(self.wallet.coins), cx0 + 32 * s, cy0 + ch / 2, 15 * s,
               WHITE, True, "left")

        row_y = 545
        for pack in COIN_PACKAGES:
            rect = R(30, row_y - 120, 340, 110)
            self.rects[pack["product_id"]] = rect
            x, yy, w, h = rect
            highlighted = pack["badge"] is not None
            glow_panel(x, yy, w, h, GOLD if highlighted else CYAN, s, 14)

            icon_r = 22 * s
            _draw_coin_icon(x + 45 * s, yy + h / 2, icon_r)

            tx = x + 90 * s
            t.draw("%d COINS" % pack["coins"], tx, yy + h - 32 * s, 20 * s,
                   WHITE, True, "left")
            if pack["badge"]:
                bw, bh = 82 * s, 22 * s
                Color(*GOLD)
                RoundedRectangle(pos=(tx, yy + h - 60 * s), size=(bw, bh),
                                 radius=[bh / 2])
                t.draw(pack["badge"], tx + bw / 2, yy + h - 49 * s, 11 * s,
                       (0.04, 0.06, 0.1, 1), True)

            bw, bh = 100 * s, 40 * s
            bxp, byp = x + w - bw - 16 * s, yy + h / 2 - bh / 2
            busy = self.buying_id == pack["product_id"]
            if busy:
                Color(0.35, 0.36, 0.4, 1)
                RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
                t.draw("...", bxp + bw / 2, byp + bh / 2, 18 * s, WHITE, True)
            else:
                Color(*GREEN)
                RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
                t.draw(pack["price_label"], bxp + bw / 2, byp + bh / 2, 16 * s,
                       (0.04, 0.06, 0.1, 1), True)

            row_y -= 125

        if Clock.get_time() < self.msg_until:
            t.draw(self.message, ox + 200 * s, oy + 55 * s, 14 * s, CYAN, True)

        t.draw("Payments are processed securely by Google Play.",
               ox + 200 * s, oy + 25 * s, 11 * s, GREY)

    @staticmethod
    def _inside(rect, x, y):
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def _on_purchase_result(self, success, coins_granted):
        self.buying_id = None
        if success:
            self._toast("+%d coins added!" % coins_granted)
        else:
            self._toast("Purchase not completed")

    def handle_touch(self, x, y):
        """Returns "back" to leave the screen, else None."""
        if self._inside(self.rects.get("back", (0, 0, 0, 0)), x, y):
            return "back"

        if self.buying_id is not None:
            return None   # a purchase is already in progress

        for pack in COIN_PACKAGES:
            rect = self.rects.get(pack["product_id"])
            if rect and self._inside(rect, x, y):
                self.buying_id = pack["product_id"]
                self.iap.buy(pack["product_id"], self._on_purchase_result)
                return None
        return None
