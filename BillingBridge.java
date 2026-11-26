package org.koshal.colorswitch;

import android.app.Activity;

import com.android.billingclient.api.AcknowledgePurchaseParams;
import com.android.billingclient.api.AcknowledgePurchaseResponseListener;
import com.android.billingclient.api.BillingClient;
import com.android.billingclient.api.BillingClientStateListener;
import com.android.billingclient.api.BillingFlowParams;
import com.android.billingclient.api.BillingResult;
import com.android.billingclient.api.ConsumeParams;
import com.android.billingclient.api.ConsumeResponseListener;
import com.android.billingclient.api.ProductDetails;
import com.android.billingclient.api.ProductDetailsResponseListener;
import com.android.billingclient.api.Purchase;
import com.android.billingclient.api.PurchasesResponseListener;
import com.android.billingclient.api.PurchasesUpdatedListener;
import com.android.billingclient.api.QueryProductDetailsParams;
import com.android.billingclient.api.QueryPurchasesParams;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.ConcurrentLinkedQueue;

/**
 * A single shared Google Play Billing connection for the whole app, used
 * for two kinds of purchase:
 *
 *   1) "remove_ads" -- one-time, NON-consumable. Bought once, owned
 *      forever, acknowledged (never consumed) so it can't be bought again.
 *
 *   2) coin packs ("coins_100", "coins_500", "coins_1000", "coins_5000")
 *      -- CONSUMABLE. Each purchase is consumed immediately after being
 *      granted, so the same pack can be bought again and again.
 *
 * Google recommends a single BillingClient per app rather than one per
 * feature, which is why this class handles both instead of each having
 * its own connection.
 *
 * Usage from Python (pyjnius):
 *   BillingBridge.init(activity)                        -- call once at startup
 *   BillingBridge.isAdsRemoved()                         -- True if already owned
 *   BillingBridge.launchRemoveAdsPurchase(activity)       -- non-consumable flow
 *   BillingBridge.launchPurchase(activity, productId)     -- any product (coins, etc.)
 *   BillingBridge.consumePurchaseSuccess()                -- poll every frame (remove_ads)
 *   BillingBridge.consumePurchaseFailed()                 -- poll every frame (any)
 *   BillingBridge.pollConsumedProductId()                 -- poll every frame (coin packs);
 *                                                             returns "" if nothing new,
 *                                                             else the product ID just granted
 *
 * IMPORTANT:
 *   - Every product ID below must exactly match a Product ID you create
 *     under Play Console > Monetize > Products > In-app products.
 *   - Purchases only work once the app is uploaded to at least an
 *     Internal Testing track on Play Console -- a plain debug APK
 *     installed via adb cannot complete a real purchase flow.
 *   - Coin pack prices (what the player is actually charged) are set in
 *     Play Console, not in this file or in Python. The values shown in
 *     coin_packages.py are a fallback/display label only, in case
 *     ProductDetails hasn't loaded yet.
 */
public class BillingBridge {

    public static final String REMOVE_ADS_SKU = "remove_ads";

    public static final String[] COIN_SKUS = {
            "coins_100", "coins_500", "coins_1000", "coins_5000"
    };
    private static final Set<String> COIN_SKU_SET =
            new HashSet<>(Arrays.asList(COIN_SKUS));

    private static BillingClient billingClient;

    private static volatile boolean ready = false;
    private static volatile boolean adsRemoved = false;
    private static volatile boolean purchaseSuccess = false;   // remove_ads only
    private static volatile boolean purchaseFailed = false;    // any purchase

    // FIFO of coin-pack product IDs that have just been granted+consumed.
    // Python polls pollConsumedProductId() once per frame and drains this.
    private static final ConcurrentLinkedQueue<String> consumedQueue =
            new ConcurrentLinkedQueue<>();

    private BillingBridge() { }

    public static void init(final Activity activity) {
        if (billingClient != null) {
            return;
        }

        billingClient = BillingClient.newBuilder(activity)
                .setListener(new PurchasesUpdatedListener() {
                    @Override
                    public void onPurchasesUpdated(BillingResult billingResult,
                                                    List<Purchase> purchases) {
                        if (billingResult.getResponseCode() == BillingClient.BillingResponseCode.OK
                                && purchases != null) {
                            for (Purchase purchase : purchases) {
                                handlePurchase(purchase);
                            }
                        } else if (billingResult.getResponseCode()
                                != BillingClient.BillingResponseCode.USER_CANCELED) {
                            purchaseFailed = true;
                        }
                        // USER_CANCELED: quietly do nothing, that's a normal outcome.
                    }
                })
                .enablePendingPurchases()
                .build();

        billingClient.startConnection(new BillingClientStateListener() {
            @Override
            public void onBillingSetupFinished(BillingResult billingResult) {
                if (billingResult.getResponseCode() == BillingClient.BillingResponseCode.OK) {
                    ready = true;
                    queryExistingPurchases();
                }
            }

            @Override
            public void onBillingServiceDisconnected() {
                ready = false;
            }
        });
    }

    private static void queryExistingPurchases() {
        QueryPurchasesParams params = QueryPurchasesParams.newBuilder()
                .setProductType(BillingClient.ProductType.INAPP)
                .build();

        billingClient.queryPurchasesAsync(params, new PurchasesResponseListener() {
            @Override
            public void onQueryPurchasesResponse(BillingResult billingResult,
                                                  List<Purchase> purchases) {
                // Only relevant for remove_ads here: any coin-pack purchase
                // that never got consumed (e.g. app closed mid-flow) will
                // also show up and gets consumed (and granted) again below,
                // which is the correct, safe behaviour for a consumable.
                for (Purchase purchase : purchases) {
                    handlePurchase(purchase);
                }
            }
        });
    }

    private static void handlePurchase(Purchase purchase) {
        if (purchase.getPurchaseState() != Purchase.PurchaseState.PURCHASED) {
            return;
        }

        for (String productId : purchase.getProducts()) {
            if (productId.equals(REMOVE_ADS_SKU)) {
                handleRemoveAdsPurchase(purchase);
            } else if (COIN_SKU_SET.contains(productId)) {
                handleConsumablePurchase(purchase, productId);
            }
        }
    }

    private static void handleRemoveAdsPurchase(Purchase purchase) {
        adsRemoved = true;
        purchaseSuccess = true;

        if (!purchase.isAcknowledged()) {
            AcknowledgePurchaseParams ackParams = AcknowledgePurchaseParams.newBuilder()
                    .setPurchaseToken(purchase.getPurchaseToken())
                    .build();
            billingClient.acknowledgePurchase(ackParams,
                    new AcknowledgePurchaseResponseListener() {
                        @Override
                        public void onAcknowledgePurchaseResponse(BillingResult billingResult) {
                            // nothing else to do
                        }
                    });
        }
    }

    private static void handleConsumablePurchase(Purchase purchase, final String productId) {
        ConsumeParams consumeParams = ConsumeParams.newBuilder()
                .setPurchaseToken(purchase.getPurchaseToken())
                .build();

        billingClient.consumeAsync(consumeParams, new ConsumeResponseListener() {
            @Override
            public void onConsumeResponse(BillingResult billingResult, String purchaseToken) {
                if (billingResult.getResponseCode() == BillingClient.BillingResponseCode.OK) {
                    // Only now, after Google confirms the consume, tell Python
                    // to grant the coins -- this is what prevents granting
                    // coins for a purchase that didn't actually go through.
                    consumedQueue.add(productId);
                } else {
                    purchaseFailed = true;
                }
            }
        });
    }

    /** Non-consumable "remove ads" purchase. */
    public static void launchRemoveAdsPurchase(final Activity activity) {
        launchPurchase(activity, REMOVE_ADS_SKU);
    }

    /** Launches the purchase flow for ANY product ID (coin packs, remove_ads, etc). */
    public static void launchPurchase(final Activity activity, final String productId) {
        if (!ready) {
            purchaseFailed = true;
            return;
        }

        List<QueryProductDetailsParams.Product> productList = new ArrayList<>();
        productList.add(
                QueryProductDetailsParams.Product.newBuilder()
                        .setProductId(productId)
                        .setProductType(BillingClient.ProductType.INAPP)
                        .build());

        QueryProductDetailsParams params = QueryProductDetailsParams.newBuilder()
                .setProductList(productList)
                .build();

        billingClient.queryProductDetailsAsync(params, new ProductDetailsResponseListener() {
            @Override
            public void onProductDetailsResponse(BillingResult billingResult,
                                                  List<ProductDetails> productDetailsList) {
                if (productDetailsList == null || productDetailsList.isEmpty()) {
                    purchaseFailed = true;
                    return;
                }

                ProductDetails details = productDetailsList.get(0);

                List<BillingFlowParams.ProductDetailsParams> paramsList = new ArrayList<>();
                paramsList.add(
                        BillingFlowParams.ProductDetailsParams.newBuilder()
                                .setProductDetails(details)
                                .build());

                BillingFlowParams flowParams = BillingFlowParams.newBuilder()
                        .setProductDetailsParamsList(paramsList)
                        .build();

                billingClient.launchBillingFlow(activity, flowParams);
            }
        });
    }

    // ---- Polled from Python, once per frame ----

    public static boolean isAdsRemoved() {
        return adsRemoved;
    }

    public static boolean consumePurchaseSuccess() {
        boolean r = purchaseSuccess;
        purchaseSuccess = false;
        return r;
    }

    public static boolean consumePurchaseFailed() {
        boolean r = purchaseFailed;
        purchaseFailed = false;
        return r;
    }

    /** Returns the product ID of a coin pack just granted, or "" if none. */
    public static String pollConsumedProductId() {
        String productId = consumedQueue.poll();
        return productId == null ? "" : productId;
    }
}
