"""
Login screen for the Colour Switch game.

Two independent sign-in methods, either or both can be used:
  - "Sign in with Google" -- this IS the Play Games Services sign-in
    from leaderboard.py; there's no separate Google login system.
  - "Sign in with Phone Number" -- real-time SMS OTP via phone_auth.py
    (Firebase Phone Auth on Android; a simulated demo flow on desktop).

There's no Kivy TextInput anywhere in this game (everything is drawn
directly on canvas and driven by tap coordinates), so phone number and
OTP entry use a plain on-screen numeric keypad rather than a real text
field -- consistent with how every other screen in this game works.
"""

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, RoundedRectangle

from ui_helpers import (CYAN, PINK, YELLOW, GREEN, WHITE, GREY,
                        draw_background, glow_panel, draw_back_arrow,
                        draw_person)

GOLD = (1.0, 0.78, 0.20, 1)

KEYPAD_ROWS = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["", "0", "\u232b"]]


class LoginScreen:
    DW, DH = 400, 700

    def __init__(self, texts, leaderboard_manager, phone_auth_manager):
        self.t = texts
        self.leaderboard = leaderboard_manager
        self.phone_auth = phone_auth_manager

        self.mode = "home"          # home / phone_number / phone_otp
        self.digits = ""            # current keypad buffer
        self.status = ""
        self.status_is_error = False
        self.busy = False

        self.rects = {}
        self.key_rects = []          # [(char, rect)]

    def on_enter(self):
        self.mode = "home"
        self.digits = ""
        self.status = ""
        self.busy = False

    # ------------------------------------------------------------
    def _set_status(self, text, is_error=False):
        self.status = text
        self.status_is_error = is_error

    def _on_code_sent(self, success, error):
        self.busy = False
        if success:
            self.mode = "phone_otp"
            self.digits = ""
            self._set_status("Code sent! Enter the 6-digit code.")
        else:
            self._set_status(error or "Could not send code", True)

    def _on_verified(self, success, error):
        self.busy = False
        if success:
            self.mode = "home"
            self.digits = ""
            self._set_status("Phone number verified!")
        else:
            self._set_status(error or "Incorrect code", True)

    # ------------------------------------------------------------
    def _draw_keypad(self, ox, oy, s, top_y):
        self.key_rects = []
        key_w, key_h, gap = 100 * s, 56 * s, 10 * s
        grid_w = key_w * 3 + gap * 2
        x0 = ox + (self.DW * s - grid_w) / 2
        y = oy + top_y * s

        for row in KEYPAD_ROWS:
            x = x0
            for ch in row:
                if ch:
                    Color(1, 1, 1, 0.10)
                    RoundedRectangle(pos=(x, y), size=(key_w, key_h), radius=[10 * s])
                    label = ch if ch != "\u232b" else "<-"
                    self.t.draw(label, x + key_w / 2, y + key_h / 2, 20 * s, WHITE, True)
                    self.key_rects.append((ch, (x, y, key_w, key_h)))
                x += key_w + gap
            y -= key_h + gap

    def _draw_digit_display(self, ox, oy, s, y, max_len, mask=False):
        cx = ox + self.DW / 2 * s
        text = self.digits if not mask else "*" * len(self.digits)
        placeholder = "_ " * max_len if not self.digits else ""
        w, h = 320 * s, 50 * s
        x = cx - w / 2
        Color(1, 1, 1, 0.06)
        RoundedRectangle(pos=(x, oy + y * s), size=(w, h), radius=[10 * s])
        shown = text if text else placeholder
        self.t.draw(shown, cx, oy + y * s + h / 2, 20 * s, WHITE, True)

    # ------------------------------------------------------------
    def draw(self):
        W, H = Window.size
        s = min(W / self.DW, H / self.DH)
        ox = (W - self.DW * s) / 2
        oy = (H - self.DH * s) / 2
        t = self.t
        cx = ox + 200 * s

        draw_background(W, H)

        bx, by, br = ox + 40 * s, oy + 640 * s, 22 * s
        self.rects["back"] = (bx - br * 1.3, by - br * 1.3, br * 2.6, br * 2.6)
        Color(1, 1, 1, 0.15)
        Ellipse(pos=(bx - br, by - br), size=(br * 2, br * 2))
        draw_back_arrow(bx, by, br * 0.5, WHITE)

        if self.mode == "home":
            t.draw("PROFILE", ox + 220 * s, oy + 640 * s, 28 * s, WHITE, True)
            self._draw_home(ox, oy, s, cx)
        elif self.mode == "phone_number":
            t.draw("PHONE NUMBER", ox + 235 * s, oy + 640 * s, 22 * s, WHITE, True)
            self._draw_phone_entry(ox, oy, s, cx)
        elif self.mode == "phone_otp":
            t.draw("ENTER CODE", ox + 220 * s, oy + 640 * s, 22 * s, WHITE, True)
            self._draw_otp_entry(ox, oy, s, cx)

    def _draw_home(self, ox, oy, s, cx):
        t = self.t

        # Google / Play Games row
        gy = oy + 540 * s
        gw, gh = 340 * s, 90 * s
        gx = cx - gw / 2
        glow_panel(gx, gy, gw, gh, CYAN, s, 16)
        draw_person(gx + 34 * s, gy + gh / 2, 14 * s, CYAN)
        if self.leaderboard.signed_in:
            name = self.leaderboard.player_name or "Player"
            t.draw("Signed in with Google", gx + 65 * s, gy + gh * 0.65, 15 * s,
                   WHITE, True, "left")
            t.draw(name, gx + 65 * s, gy + gh * 0.32, 13 * s, GREEN, False, "left")
            self.rects["google_action"] = None
        else:
            t.draw("Not signed in", gx + 65 * s, gy + gh * 0.65, 15 * s, WHITE, True, "left")
            bw, bh = 150 * s, 40 * s
            bxp, byp = gx + gw - bw - 14 * s, gy + (gh - bh) / 2
            self.rects["google_action"] = (bxp, byp, bw, bh)
            Color(*CYAN)
            RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
            t.draw("SIGN IN", bxp + bw / 2, byp + bh / 2, 13 * s, (0.04, 0.06, 0.1, 1), True)

        # Phone row
        py = oy + 430 * s
        pw, ph = 340 * s, 90 * s
        px = cx - pw / 2
        glow_panel(px, py, pw, ph, PINK, s, 16)
        if self.phone_auth.is_signed_in():
            phone = self.phone_auth.get_phone_number() or "Verified"
            t.draw("Signed in with Phone", px + 20 * s, py + ph * 0.65, 15 * s,
                   WHITE, True, "left")
            t.draw(phone, px + 20 * s, py + ph * 0.32, 13 * s, GREEN, False, "left")
            bw, bh = 110 * s, 36 * s
            bxp, byp = px + pw - bw - 14 * s, py + (ph - bh) / 2
            self.rects["phone_action"] = (bxp, byp, bw, bh)
            Color(0.55, 0.15, 0.2, 1)
            RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
            t.draw("SIGN OUT", bxp + bw / 2, byp + bh / 2, 11 * s, WHITE, True)
        else:
            t.draw("Not signed in", px + 20 * s, py + ph * 0.65, 15 * s, WHITE, True, "left")
            bw, bh = 150 * s, 40 * s
            bxp, byp = px + pw - bw - 14 * s, py + (ph - bh) / 2
            self.rects["phone_action"] = (bxp, byp, bw, bh)
            Color(*PINK)
            RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
            t.draw("USE PHONE", bxp + bw / 2, byp + bh / 2, 12 * s, (0.04, 0.06, 0.1, 1), True)

        if self.status:
            color = (0.95, 0.35, 0.4, 1) if self.status_is_error else GREEN
            t.draw(self.status, cx, oy + 350 * s, 13 * s, color, True)

        t.draw("Signing in lets you appear on the live leaderboard.",
               cx, oy + 60 * s, 11 * s, GREY, True)

    def _draw_phone_entry(self, ox, oy, s, cx):
        t = self.t
        t.draw("Enter your number with country code", cx, oy + 590 * s, 13 * s, GREY, True)
        t.draw("example: 91XXXXXXXXXX", cx, oy + 568 * s, 11 * s, GREY, True)
        self._draw_digit_display(ox, oy, s, 500, 15)

        if self.status:
            color = (0.95, 0.35, 0.4, 1) if self.status_is_error else GREEN
            t.draw(self.status, cx, oy + 460 * s, 12 * s, color, True)

        self._draw_keypad(ox, oy, s, 400)

        bw, bh = 220 * s, 56 * s
        bxp, byp = cx - bw / 2, oy + 90 * s
        ready = len(self.digits) >= 8 and not self.busy
        self.rects["send_code"] = (bxp, byp, bw, bh) if ready else None
        Color(*(GOLD if ready else (0.3, 0.32, 0.4, 1)))
        RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
        label = "SENDING\u2026" if self.busy else "SEND CODE"
        t.draw(label, cx, byp + bh / 2, 18 * s, (0.04, 0.06, 0.1, 1), True)

    def _draw_otp_entry(self, ox, oy, s, cx):
        t = self.t
        t.draw("Enter the 6-digit code we texted you", cx, oy + 590 * s, 13 * s, GREY, True)
        self._draw_digit_display(ox, oy, s, 500, 6)

        if self.status:
            color = (0.95, 0.35, 0.4, 1) if self.status_is_error else GREEN
            t.draw(self.status, cx, oy + 460 * s, 12 * s, color, True)

        self._draw_keypad(ox, oy, s, 400)

        bw, bh = 220 * s, 56 * s
        bxp, byp = cx - bw / 2, oy + 90 * s
        ready = len(self.digits) == 6 and not self.busy
        self.rects["verify_code"] = (bxp, byp, bw, bh) if ready else None
        Color(*(GREEN if ready else (0.3, 0.32, 0.4, 1)))
        RoundedRectangle(pos=(bxp, byp), size=(bw, bh), radius=[bh / 2])
        label = "VERIFYING\u2026" if self.busy else "VERIFY"
        t.draw(label, cx, byp + bh / 2, 18 * s, (0.04, 0.06, 0.1, 1), True)

    # ------------------------------------------------------------
    @staticmethod
    def _inside(rect, x, y):
        if not rect:
            return False
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def _handle_keypad(self, x, y, max_len):
        for ch, rect in self.key_rects:
            if self._inside(rect, x, y):
                if ch == "\u232b":
                    self.digits = self.digits[:-1]
                elif len(self.digits) < max_len:
                    self.digits += ch
                return True
        return False

    def handle_touch(self, x, y):
        """Returns "back" to leave the screen entirely, else None."""
        if self._inside(self.rects.get("back"), x, y):
            if self.mode == "home":
                return "back"
            if self.mode == "phone_otp":
                self.mode = "phone_number"
            else:
                self.mode = "home"
            self.status = ""
            return None

        if self.mode == "home":
            if self._inside(self.rects.get("google_action"), x, y):
                self.leaderboard.sign_in()
                self._set_status("Opening Google sign-in\u2026")
            elif self._inside(self.rects.get("phone_action"), x, y):
                if self.phone_auth.is_signed_in():
                    self.phone_auth.sign_out()
                    self._set_status("Signed out of phone number")
                else:
                    self.mode = "phone_number"
                    self.digits = ""
                    self.status = ""

        elif self.mode == "phone_number":
            if self._handle_keypad(x, y, 15):
                return None
            if self._inside(self.rects.get("send_code"), x, y):
                self.busy = True
                self._set_status("")
                self.phone_auth.send_code("+" + self.digits, self._on_code_sent)

        elif self.mode == "phone_otp":
            if self._handle_keypad(x, y, 6):
                return None
            if self._inside(self.rects.get("verify_code"), x, y):
                self.busy = True
                self._set_status("")
                self.phone_auth.verify_code(self.digits, self._on_verified)

        return None
