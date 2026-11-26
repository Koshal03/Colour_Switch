"""
Monetisation for the Colour Switch game:
  - a rewarded video ad the player can watch to continue after dying
  - a one-time "Remove Ads" purchase (which also grants a free,
    ad-free continue from then on, since the player already paid)

On Android this drives the AdsBridge / BillingBridge Java classes via
pyjnius. Off Android (desktop testing, or if the Android bridge classes
aren't present in this build) it falls back to a harmless simulation:
"ads" instantly succeed after a short delay and the purchase instantly
succeeds, so you can build and test the game-over/continue/settings flow
without a device, an AdMob account, or a Play Console listing.

IMPORTANT: the Android side of this (AdsBridge.java, BillingBridge.java)
has not been run on a real device from here -- I have no Android build
tools or phone in this environment. Treat first real-device runs as a
test pass, not a guarantee.
"""

import time  # noqa: F401 (kept for reference; timers below use dt, not wall clock)

IS_ANDROID = True
try:
    from jnius import autoclass
    _PythonActivity = autoclass("org.kivy.android.PythonActivity")
    _AdsBridge = autoclass("org.koshal.colorswitch.AdsBridge")
    _BillingBridge = autoclass("org.koshal.colorswitch.BillingBridge")
    _activity = _PythonActivity.mActivity
except Exception:
    IS_ANDROID = False

REMOVE_ADS_PRICE = "$1.99"   # display only -- the real price is set in
                             # Play Console against the "remove_ads" product


class AdsManager:
    """Call update(dt) once per frame from the main game loop."""

    def __init__(self, store):
        self.store = store
        self.ads_removed = self._load_ads_removed()

        self._reward_cb = None
        self._purchase_cb = None
        self._sim_reward_timer = 0     # desktop simulation: counts down via dt
        self._sim_purchase_timer = 0

        if IS_ANDROID:
            try:
                _BillingBridge.init(_activity)
                _AdsBridge.init(_activity)
            except Exception:
                pass

    # ------------------------------------------------------------
    def _load_ads_removed(self):
        try:
            if self.store.exists("purchases"):
                return bool(self.store.get("purchases").get("ads_removed", False))
        except Exception:
            pass
        return False

    def _save_ads_removed(self):
        try:
            self.store.put("purchases", ads_removed=self.ads_removed)
        except Exception:
            pass

    # ------------------------------------------------------------
    # PER-FRAME UPDATE - resolves whichever async flow is in progress
    # ------------------------------------------------------------
    def update(self, dt):
        if self._reward_cb is not None:
            self._poll_reward(dt)
        if self._purchase_cb is not None:
            self._poll_purchase(dt)

    def _poll_reward(self, dt):
        if not IS_ANDROID:
            self._sim_reward_timer -= dt
            if self._sim_reward_timer <= 0:
                cb, self._reward_cb = self._reward_cb, None
                cb(True)
            return
        try:
            if _AdsBridge.consumeRewardEarned():
                cb, self._reward_cb = self._reward_cb, None
                cb(True)
                return
            if _AdsBridge.consumeAdClosed() or _AdsBridge.consumeAdFailed():
                cb, self._reward_cb = self._reward_cb, None
                cb(False)
        except Exception:
            cb, self._reward_cb = self._reward_cb, None
            cb(False)

    def _poll_purchase(self, dt):
        if not IS_ANDROID:
            self._sim_purchase_timer -= dt
            if self._sim_purchase_timer <= 0:
                self.ads_removed = True
                self._save_ads_removed()
                cb, self._purchase_cb = self._purchase_cb, None
                cb(True)
            return
        try:
            if _BillingBridge.isAdsRemoved() and not self.ads_removed:
                self.ads_removed = True
                self._save_ads_removed()
            if _BillingBridge.consumePurchaseSuccess():
                cb, self._purchase_cb = self._purchase_cb, None
                cb(True)
            elif _BillingBridge.consumePurchaseFailed():
                cb, self._purchase_cb = self._purchase_cb, None
                cb(False)
        except Exception:
            cb, self._purchase_cb = self._purchase_cb, None
            cb(False)

    # ------------------------------------------------------------
    # REWARDED "WATCH AD TO CONTINUE"
    # ------------------------------------------------------------
    def rewarded_ad_ready(self):
        if self.ads_removed:
            return True   # paid players always get a free continue
        if not IS_ANDROID:
            return True   # desktop: always "ready" (simulated)
        try:
            return _AdsBridge.isReady()
        except Exception:
            return False

    def show_rewarded_ad(self, on_result):
        """on_result(bool earned) fires once the ad flow finishes."""
        self._reward_cb = on_result

        if self.ads_removed:
            # already paid -- skip the ad entirely, continue for free
            cb, self._reward_cb = self._reward_cb, None
            cb(True)
            return

        if not IS_ANDROID:
            self._sim_reward_timer = 1.0
            return

        try:
            _AdsBridge.showRewardedAd(_activity)
        except Exception:
            cb, self._reward_cb = self._reward_cb, None
            cb(False)

    # ------------------------------------------------------------
    # "REMOVE ADS" PURCHASE
    # ------------------------------------------------------------
    def buy_remove_ads(self, on_result):
        """on_result(bool success) fires once the purchase flow finishes."""
        self._purchase_cb = on_result

        if not IS_ANDROID:
            self._sim_purchase_timer = 0.6
            return

        try:
            _BillingBridge.launchRemoveAdsPurchase(_activity)
        except Exception:
            cb, self._purchase_cb = self._purchase_cb, None
            cb(False)
