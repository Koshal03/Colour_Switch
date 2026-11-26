"""
Phone number sign-in with real-time SMS OTP, via Firebase Authentication
(see java_src/.../PhoneAuthBridge.java). This is a separate sign-in
method from Google Play Games (leaderboard.py) -- a player can use
either, independently of the other.

Off Android (desktop testing) this simulates sending and verifying a
code with no real SMS or Firebase project involved: any phone number
"sends" a demo code of 123456, which is the only code that verifies
successfully. This lets the login screen be fully tested here.

IMPORTANT: I have not been able to run the real Firebase Phone Auth
flow from this environment -- no device, no Firebase project to test
against, and wiring Firebase into a Buildozer/python-for-android build
is the most fragile part of this whole game's setup (see the separate
setup notes). Treat the first real OTP test on a device as a genuine
test pass, not a formality.
"""

DEMO_OTP = "123456"   # desktop-only fallback code, see module docstring

IS_ANDROID = True
try:
    from jnius import autoclass
    _PythonActivity = autoclass("org.kivy.android.PythonActivity")
    _PhoneAuthBridge = autoclass("org.koshal.colorswitch.PhoneAuthBridge")
    _activity = _PythonActivity.mActivity
except Exception:
    IS_ANDROID = False


class PhoneAuthManager:
    """Call update(dt) once per frame from the main game loop."""

    def __init__(self):
        self._code_sent_cb = None
        self._verify_cb = None
        self._sim_stage = None      # "sending" / "verifying", desktop only
        self._sim_timer = 0
        self._sim_phone = ""
        self._sim_signed_in = False

        if IS_ANDROID:
            try:
                _PhoneAuthBridge.init(_activity)
            except Exception:
                pass

    # ------------------------------------------------------------
    def is_signed_in(self):
        if not IS_ANDROID:
            return self._sim_signed_in
        try:
            return bool(_PhoneAuthBridge.isSignedIn())
        except Exception:
            return False

    def get_phone_number(self):
        if not IS_ANDROID:
            return self._sim_phone if self._sim_signed_in else ""
        try:
            return _PhoneAuthBridge.getPhoneNumber() or ""
        except Exception:
            return ""

    def sign_out(self):
        if not IS_ANDROID:
            self._sim_signed_in = False
            self._sim_phone = ""
            return
        try:
            _PhoneAuthBridge.signOut()
        except Exception:
            pass

    # ------------------------------------------------------------
    def update(self, dt):
        if not IS_ANDROID:
            if self._sim_stage and self._sim_timer > 0:
                self._sim_timer -= dt
                if self._sim_timer <= 0:
                    self._finish_sim()
            return

        if self._code_sent_cb is not None:
            try:
                if _PhoneAuthBridge.consumeCodeSent():
                    cb, self._code_sent_cb = self._code_sent_cb, None
                    cb(True, "")
                elif _PhoneAuthBridge.consumeSignInFailed():
                    err = _PhoneAuthBridge.consumeLastError()
                    cb, self._code_sent_cb = self._code_sent_cb, None
                    cb(False, err or "Could not send code")
            except Exception:
                cb, self._code_sent_cb = self._code_sent_cb, None
                cb(False, "Could not send code")

        if self._verify_cb is not None:
            try:
                if _PhoneAuthBridge.consumeSignInSuccess():
                    cb, self._verify_cb = self._verify_cb, None
                    cb(True, "")
                elif _PhoneAuthBridge.consumeSignInFailed():
                    err = _PhoneAuthBridge.consumeLastError()
                    cb, self._verify_cb = self._verify_cb, None
                    cb(False, err or "Incorrect code")
            except Exception:
                pass

    # ------------------------------------------------------------
    def send_code(self, phone_number, on_result):
        """phone_number must include the country code, e.g. '+919876543210'.
        on_result(success: bool, error: str) fires once Firebase confirms
        the SMS was sent (not once it arrives)."""
        self._code_sent_cb = on_result

        if not IS_ANDROID:
            self._sim_phone = phone_number
            self._sim_stage = "sending"
            self._sim_timer = 1.0
            return

        try:
            _PhoneAuthBridge.sendCode(_activity, phone_number)
        except Exception:
            cb, self._code_sent_cb = self._code_sent_cb, None
            cb(False, "Could not send code")

    def verify_code(self, code, on_result):
        """on_result(success: bool, error: str) fires once verified."""
        self._verify_cb = on_result

        if not IS_ANDROID:
            self._pending_code = code
            self._sim_stage = "verifying"
            self._sim_timer = 0.8
            return

        try:
            _PhoneAuthBridge.verifyCode(code)
        except Exception:
            cb, self._verify_cb = self._verify_cb, None
            cb(False, "Verification failed")

    def _finish_sim(self):
        stage, self._sim_stage = self._sim_stage, None
        if stage == "sending":
            cb, self._code_sent_cb = self._code_sent_cb, None
            if cb:
                cb(True, "")
        elif stage == "verifying":
            cb, self._verify_cb = self._verify_cb, None
            ok = getattr(self, "_pending_code", "") == DEMO_OTP
            self._sim_signed_in = ok
            if cb:
                cb(ok, "" if ok else "Incorrect code (demo code is %s)" % DEMO_OTP)
