"""
Settings for the Colour Switch game.

  - Sound ON / OFF (saved on the phone)
  - Remove Ads (one-time purchase; also grants free continues)
  - Share with friends (opens the Android share menu)
  - Support (opens your email app -> SUPPORT_EMAIL)
"""

import webbrowser

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, RoundedRectangle

from ui_helpers import (CYAN, PINK, YELLOW, GREEN, WHITE, GREY,
                        draw_background, glow_panel, draw_back_arrow,
                        draw_share_icon, draw_mail_icon, draw_speaker)
from ads import REMOVE_ADS_PRICE

# ============ CHANGE THESE ============
SUPPORT_EMAIL = "koshal3.sea@gmail.com"
APP_NAME = "Colour Switch Game"
# Put your real Play Store link here after you publish the game:
SHARE_LINK = "https://play.google.com/store/apps/details?id=org.test.colourswitch"
VERSION = "v1.0"
# ======================================

SHARE_TEXT = ("Try %s - the endless fun game! Tap, change colour and "
              "survive.\n%s" % (APP_NAME, SHARE_LINK))


# ------------------------------------------------------------
# SAVED SETTINGS
# ------------------------------------------------------------
class GameSettings:

    def __init__(self, store):
        self.store = store
        self.sound_on = True
        try:
            if store.exists("settings"):
                self.sound_on = bool(store.get("settings").get("sound_on", True))
        except Exception:
            pass

    def toggle_sound(self):
        self.sound_on = not self.sound_on
        try:
            self.store.put("settings", sound_on=self.sound_on)
        except Exception:
            pass


# ------------------------------------------------------------
# ACTIONS
# ------------------------------------------------------------
def _copy(text):
    try:
        from kivy.core.clipboard import Clipboard
        Clipboard.copy(text)
        return True
    except Exception:
        return False


def share_app():
    """Android: opens the share sheet. Desktop: copies the text."""
    try:
        from jnius import autoclass, cast
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        String = autoclass("java.lang.String")
        intent = Intent()
        intent.setAction(Intent.ACTION_SEND)
        intent.putExtra(Intent.EXTRA_TEXT,
                        cast("java.lang.CharSequence", String(SHARE_TEXT)))
        intent.setType("text/plain")
        chooser = Intent.createChooser(
            intent, cast("java.lang.CharSequence", String("Share with friends")))
        PythonActivity.mActivity.startActivity(chooser)
        return "Choose an app to share"
    except Exception:
        _copy(SHARE_TEXT)
        return "Share text copied - paste it to a friend"


def contact_support():
    """Android: opens the email app. Desktop: copies the address."""
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        intent = Intent(Intent.ACTION_SENDTO)
        intent.setData(Uri.parse("mailto:" + SUPPORT_EMAIL))
        PythonActivity.mActivity.startActivity(intent)
        return "Opening your email app..."
    except Exception:
        _copy(SUPPORT_EMAIL)
        try:
            webbrowser.open("mailto:" + SUPPORT_EMAIL)
        except Exception:
            pass
        return "Email copied: " + SUPPORT_EMAIL


# ------------------------------------------------------------
# SCREEN
# ------------------------------------------------------------
class SettingsScreen:
    DW, DH = 400, 700      # design size, scaled to the real window

    def __init__(self, texts, settings, ads=None):
        self.t = texts
        self.settings = settings
        self.ads = ads          # set by main.py right after construction
        self.rects = {}
        self.message = ""
        self.msg_until = 0
        self.purchasing = False

    def _toast(self, text):
        self.message = text
        self.msg_until = Clock.get_time() + 3

    def draw(self):
        W, H = Window.size
        s = min(W / self.DW, H / self.DH)
        ox = (W - self.DW * s) / 2
        oy = (H - self.DH * s) / 2
        t = self.t

        def R(x, y, w, h):
            return (ox + x * s, oy + y * s, w * s, h * s)

        draw_background(W, H)

        # back button + title
        bx, by, br = ox + 40 * s, oy + 640 * s, 22 * s
        self.rects["back"] = (bx - br * 1.3, by - br * 1.3, br * 2.6, br * 2.6)
        Color(1, 1, 1, 0.15)
        Ellipse(pos=(bx - br, by - br), size=(br * 2, br * 2))
        draw_back_arrow(bx, by, br * 0.5, WHITE)
        t.draw("SETTINGS", ox + 215 * s, oy + 640 * s, 32 * s, WHITE, True)

        ads_removed = bool(self.ads and self.ads.ads_removed)

        rows = [("sound", 540, CYAN), ("remove_ads", 430, YELLOW),
                ("share", 320, GREEN), ("support", 210, PINK)]
        for key, y, color in rows:
            rect = R(30, y, 340, 80)
            self.rects[key] = rect
            x, yy, w, h = rect
            glow_panel(x, yy, w, h, color, s)
            icon_x, icon_y = x + w - 45 * s, yy + h / 2

            if key == "sound":
                on = self.settings.sound_on
                t.draw("SOUND", x + 20 * s, yy + 52 * s, 20 * s, WHITE, True, "left")
                t.draw("ON" if on else "OFF", x + 20 * s, yy + 26 * s, 14 * s,
                       GREEN if on else GREY, True, "left")
                tw, th = 62 * s, 32 * s
                tx, ty = x + w - 85 * s, yy + h / 2 - th / 2
                Color(*(GREEN if on else (0.3, 0.32, 0.4, 1)))
                RoundedRectangle(pos=(tx, ty), size=(tw, th), radius=[th / 2])
                Color(1, 1, 1, 1)
                kx = tx + tw - th + 3 * s if on else tx + 3 * s
                Ellipse(pos=(kx, ty + 3 * s), size=(th - 6 * s, th - 6 * s))
                draw_speaker(x + w - 110 * s, icon_y, 9 * s, WHITE, not on)

            elif key == "remove_ads":
                if ads_removed:
                    t.draw("ADS REMOVED", x + 20 * s, yy + 52 * s, 20 * s,
                           GREEN, True, "left")
                    t.draw("Thanks for supporting the game!", x + 20 * s,
                           yy + 26 * s, 13 * s, GREY, False, "left")
                    Color(*GREEN)
                    Ellipse(pos=(icon_x - 12 * s, icon_y - 12 * s),
                           size=(24 * s, 24 * s))
                    t.draw("\u2713", icon_x, icon_y, 16 * s, (0.04, 0.06, 0.1, 1), True)
                elif self.purchasing:
                    t.draw("REMOVE ADS", x + 20 * s, yy + 52 * s, 20 * s,
                           WHITE, True, "left")
                    t.draw("Processing...", x + 20 * s, yy + 26 * s, 13 * s,
                           GREY, False, "left")
                else:
                    t.draw("REMOVE ADS", x + 20 * s, yy + 52 * s, 20 * s,
                           WHITE, True, "left")
                    t.draw("No more ads + free continues", x + 20 * s,
                           yy + 26 * s, 13 * s, GREY, False, "left")
                    bw, bh = 78 * s, 34 * s
                    bxp, byp = x + w - bw - 16 * s, yy + h / 2 - bh / 2
                    Color(*YELLOW)
                    RoundedRectangle(pos=(bxp, byp), size=(bw, bh),
                                     radius=[bh / 2])
                    t.draw(REMOVE_ADS_PRICE, bxp + bw / 2, byp + bh / 2,
                           14 * s, (0.04, 0.06, 0.1, 1), True)

            elif key == "share":
                t.draw("SHARE WITH FRIENDS", x + 20 * s, yy + 52 * s, 20 * s,
                       WHITE, True, "left")
                t.draw("Invite your friends to play", x + 20 * s, yy + 26 * s,
                       13 * s, GREY, False, "left")
                draw_share_icon(icon_x, icon_y, 12 * s, YELLOW)

            else:
                t.draw("SUPPORT", x + 20 * s, yy + 52 * s, 20 * s, WHITE, True, "left")
                t.draw(SUPPORT_EMAIL, x + 20 * s, yy + 26 * s, 14 * s, PINK,
                       False, "left")
                draw_mail_icon(icon_x, icon_y, 13 * s, PINK)

        # message
        if Clock.get_time() < self.msg_until:
            t.draw(self.message, ox + 200 * s, oy + 130 * s, 15 * s, CYAN, True)

        t.draw("%s  %s" % (APP_NAME, VERSION), ox + 200 * s, oy + 40 * s,
               12 * s, GREY)

    @staticmethod
    def _inside(rect, x, y):
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def _on_purchase_result(self, success):
        self.purchasing = False
        if success:
            self._toast("Ads removed - thank you!")
        else:
            self._toast("Purchase not completed")

    def handle_touch(self, x, y):
        """Returns "back" when the user leaves the settings screen."""
        for key in ("back", "sound", "remove_ads", "share", "support"):
            rect = self.rects.get(key)
            if rect and self._inside(rect, x, y):
                if key == "back":
                    return "back"
                if key == "sound":
                    self.settings.toggle_sound()
                elif key == "remove_ads":
                    if self.ads and not self.ads.ads_removed and not self.purchasing:
                        self.purchasing = True
                        self.ads.buy_remove_ads(self._on_purchase_result)
                elif key == "share":
                    self._toast(share_app())
                else:
                    self._toast(contact_support())
                return None
        return None