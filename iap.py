"""
In-app purchases for real-money coin packages, via Google Play Billing.

This drives BillingBridge.launchPurchase() / pollConsumedProductId() (see
java_src/.../BillingBridge.java) for the CONSUMABLE coin packs defined in
coin_packages.py. It shares the same underlying BillingClient as the
"Remove Ads" purchase in ads.py -- Google recommends one BillingClient
per app, not one per feature.

On Android:
  1. buy(product_id, callback) launches Google's real payment sheet.
  2. Once the player pays, Google calls back into BillingBridge, which
     consumes the purchase (so it can be bought again) and only THEN
     queues the product ID for Python to see.
  3. update(dt) polls for that queued product ID every frame, and only
     grants coins once Google has actually confirmed the purchase.

This order matters: coins are never granted before Google confirms the
purchase went through, so a cancelled or failed purchase grants nothing.

Off Android (desktop testing) this simulates a successful purchase after
a short delay, so you can test the "Get Coins" screen and the
coin-crediting logic without a device, a Play Console listing, or real
money.

IMPORTANT: I have not been able to run the real Android purchase flow
from this environment (no Android build tools, no device, no Play
Console listing to test against) -- treat the first real purchases on a
release track as a genuine test pass, not a formality.
"""

IS_ANDROID = True
try:
    from jnius import autoclass
    _PythonActivity = autoclass("org.kivy.android.PythonActivity")
    _BillingBridge = autoclass("org.koshal.colorswitch.BillingBridge")
    _activity = _PythonActivity.mActivity
except Exception:
    IS_ANDROID = False

from coin_packages import coins_for_product


class IAPManager:
    """Call update(dt) once per frame from the main game loop."""

    def __init__(self, wallet):
        self.wallet = wallet
        self._purchase_cb = None
        self._pending_product_id = None
        self._sim_timer = 0

    # ------------------------------------------------------------
    def update(self, dt):
        if not IS_ANDROID:
            if self._purchase_cb is not None:
                self._sim_timer -= dt
                if self._sim_timer <= 0:
                    self._finish(self._pending_product_id, True)
            return

        try:
            granted_id = _BillingBridge.pollConsumedProductId()
        except Exception:
            granted_id = ""

        if granted_id:
            self._finish(granted_id, True)
            return

        if self._purchase_cb is not None:
            try:
                failed = _BillingBridge.consumePurchaseFailed()
            except Exception:
                failed = True
            if failed:
                self._finish(self._pending_product_id, False)

    # ------------------------------------------------------------
    def buy(self, product_id, on_result):
        """on_result(success: bool, coins_granted: int) fires once the
        purchase flow finishes (successfully, cancelled, or failed)."""
        self._purchase_cb = on_result
        self._pending_product_id = product_id

        if not IS_ANDROID:
            self._sim_timer = 1.0
            return

        try:
            _BillingBridge.launchPurchase(_activity, product_id)
        except Exception:
            self._finish(product_id, False)

    def _finish(self, product_id, success):
        cb, self._purchase_cb = self._purchase_cb, None
        self._pending_product_id = None
        if cb is None:
            return

        coins = 0
        if success and product_id:
            coins = coins_for_product(product_id)
            if coins:
                self.wallet.add_coins(coins)

        cb(success and coins > 0, coins)
