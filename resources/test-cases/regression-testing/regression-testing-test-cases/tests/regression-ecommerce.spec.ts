import { expect, test, type Page } from '@playwright/test';
import {
  CART_STORAGE_KEY,
  ORDERS_STORAGE_KEY,
  applyCheckoutCoupon,
  belowFreeShippingBoundaryCart,
  buildCanonicalCart,
  canonicalCart,
  canonicalCartWithoutCoupon,
  canonicalOrderWithRemovedSku,
  canonicalOrders,
  paidOrder,
  ready,
  readyWithStorage,
  selectCountry,
  setStorageAndReload,
  smallCartWithoutCoupon,
  thresholdAfterDiscountCart,
} from './helpers';

const catalogUrl = '/playground/ecommerce-flow/catalog-cart?seed=42&stock=unlimited';
const checkoutUrl = '/playground/ecommerce-flow/checkout?seed=42&mode=advanced&stock=unlimited';
const ordersUrl = '/playground/ecommerce-flow/orders?seed=42';

async function expectCanonicalCartTotals(page: Page): Promise<void> {
  await expect(page.locator('#shop-cart')).toHaveAttribute('data-cart-count', '3');
  await expect(page.locator('#shop-cart')).toHaveAttribute('data-line-count', '2');
  await expect(page.locator('#shop-cart-totals')).toHaveAttribute('data-subtotal-cents', '14150');
  await expect(page.locator('#shop-cart-totals')).toHaveAttribute('data-discount-cents', '2122');
  await expect(page.locator('#shop-cart-totals')).toHaveAttribute('data-shipping-cents', '0');
  await expect(page.locator('#shop-cart-totals')).toHaveAttribute('data-tax-cents', '962');
  await expect(page.locator('#shop-cart-totals')).toHaveAttribute('data-total-cents', '12990');
}

async function seedCheckoutCart(page: Page, cart: unknown): Promise<void> {
  await readyWithStorage(page, checkoutUrl, CART_STORAGE_KEY, cart);
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-mode', 'advanced');
}

test('TC-REG-001 seeded catalog renders the revenue surface', async ({ page }) => {
  await ready(page, catalogUrl);

  await expect(page.locator('#shop-catalog')).toHaveAttribute('data-catalog-state', 'ready');
  await expect(page.locator('#shop-catalog')).toHaveAttribute('data-seed', '42');
  await expect(page.locator('#shop-catalog')).toHaveAttribute('data-stock-mode', 'unlimited');
  await expect(page.locator('#shop-catalog')).toHaveAttribute('data-product-count', '16');
  await expect(page.locator('#shop-product-SKU-1001')).toHaveAttribute('data-price-cents', '1650');
  await expect(page.locator('#shop-product-SKU-1002')).toHaveAttribute('data-price-cents', '6250');
  await expect(page.locator('#shop-cart')).toHaveAttribute('data-cart-state', 'empty');
  await expect(page.locator('#shop-cart')).toHaveAttribute('data-checkout-blocked', 'true');
});

test('TC-REG-002 canonical cart preserves exact money math', async ({ page }) => {
  await ready(page, catalogUrl);
  await buildCanonicalCart(page);
  await expectCanonicalCartTotals(page);
});

test('TC-REG-003 cart state survives a browser reload', async ({ page }) => {
  await ready(page, catalogUrl);
  await buildCanonicalCart(page);

  await page.reload({ waitUntil: 'domcontentloaded' });
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  await expectCanonicalCartTotals(page);
});

test('TC-REG-004 checkout validation and payment outcomes stay deterministic', async ({ page }) => {
  await seedCheckoutCart(page, canonicalCart);

  await page.locator('#shop-continue-payment').click();
  await expect(page.locator('#shop-shipping-errors')).toHaveAttribute('data-error-count', '6');

  await page.locator('#ship-full-name').fill('Ada Lovelace');
  await page.locator('#ship-email').fill('ada@qaplayground.test');
  await page.locator('#ship-address').fill('12 Analytical Engine Way');
  await page.locator('#ship-city').fill('London');
  await page.locator('#ship-zip').fill('N1 9GU');
  await selectCountry(page, 'US');
  await page.locator('#shop-continue-payment').click();
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-step', 'payment');

  await page.locator('#pay-card-name').fill('Ada Lovelace');
  await page.locator('#pay-card-number').fill('4000 0000 0000 0002');
  await page.locator('#pay-expiry').fill('12/35');
  await page.locator('#pay-cvc').fill('123');
  await page.locator('#shop-place-order').click();
  await expect(page.locator('#shop-payment-result')).toHaveAttribute('data-payment-result', 'rejected');
  await expect(page.locator('#shop-payment-result')).toHaveAttribute('data-result-code', 'card-declined');

  await page.locator('#pay-card-number').fill('4242 4242 4242 4242');
  await page.locator('#shop-place-order').click();
  await expect(page.locator('#shop-confirmation')).toHaveAttribute('data-order-id', 'ORD-C9670970');
  await expect(page.locator('#shop-confirmation')).toHaveAttribute('data-total-cents', '12990');
  await expect(page.locator('#shop-confirmation')).toHaveAttribute('data-item-count', '3');
  await expect(page.locator('#shop-confirmation')).toHaveAttribute('data-payment-method', 'card');
  await expect(page.locator('#shop-confirmation')).toHaveAttribute('data-payment-status', 'paid');
});

test('TC-REG-005 stale cart data triggers explicit revalidation', async ({ page }) => {
  const staleCart = {
    items: [
      { sku: 'SKU-1001', quantity: 1, unitPriceCents: 9999 },
      { sku: 'SKU-1002', quantity: 2, unitPriceCents: 6250 },
    ],
    couponCode: 'QAP-XXXX',
  };
  await seedCheckoutCart(page, staleCart);

  await expect(page.locator('#shop-revalidation')).toHaveAttribute('data-status', 'issues');
  await expect(page.locator('#shop-revalidation')).toHaveAttribute('data-issue-count', '2');
  await expect(page.locator('#shop-revalidation-price-changed-SKU-1001')).toHaveAttribute('data-issue-type', 'price-changed');
  await expect(page.locator('#shop-revalidation-price-changed-SKU-1001')).toHaveAttribute('data-previous-price-cents', '9999');
  await expect(page.locator('#shop-revalidation-price-changed-SKU-1001')).toHaveAttribute('data-current-price-cents', '1650');
  await expect(page.locator('#shop-revalidation-coupon-no-longer-valid')).toHaveAttribute('data-issue-type', 'coupon-no-longer-valid');
});

test('TC-REG-006 advanced coupon rules keep distinct states and totals', async ({ page }) => {
  await seedCheckoutCart(page, canonicalCartWithoutCoupon);
  await selectCountry(page, 'UY');

  await applyCheckoutCoupon(page, 'QAP-FIXED500');
  await expect(page.locator('#shop-checkout-coupon-status')).toHaveAttribute('data-coupon-state', 'valid');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-discount-cents', '500');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '16653');

  await applyCheckoutCoupon(page, 'QAP-EXPIRED');
  await expect(page.locator('#shop-checkout-coupon-status')).toHaveAttribute('data-coupon-state', 'expired');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-discount-cents', '0');

  await seedCheckoutCart(page, smallCartWithoutCoupon);
  await selectCountry(page, 'US');
  await applyCheckoutCoupon(page, 'QAP-MIN20');
  await expect(page.locator('#shop-checkout-coupon-status')).toHaveAttribute('data-coupon-state', 'below-minimum');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-discount-cents', '0');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '2481');

  await applyCheckoutCoupon(page, 'QAP-FREESHIP');
  await expect(page.locator('#shop-checkout-coupon-status')).toHaveAttribute('data-coupon-state', 'valid');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '0');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '1782');
  await page.locator('#ship-method-express').check();
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '1499');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '3281');
});

test('TC-REG-007 shipping method and country tax matrix stays exact', async ({ page }) => {
  await seedCheckoutCart(page, canonicalCart);

  await selectCountry(page, 'UY');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '14674');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-tax-cents', '2646');
  await page.locator('#ship-method-express').check();
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '1499');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '16173');

  await page.locator('#ship-method-standard').check();
  await selectCountry(page, 'ES');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-tax-cents', '2525');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '14553');
  await selectCountry(page, 'GB');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-tax-cents', '2405');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '14433');
  await selectCountry(page, 'US');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-tax-cents', '962');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '12990');

  await seedCheckoutCart(page, smallCartWithoutCoupon);
  await selectCountry(page, 'US');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '699');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '2481');
  await page.locator('#ship-method-pickup').check();
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '0');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '1782');
  await page.locator('#ship-method-express').check();
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '1499');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '3281');

  await page.locator('#ship-method-standard').check();
  await applyCheckoutCoupon(page, 'QAP-FREESHIP');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '0');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '1782');
  await page.locator('#ship-method-express').check();
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '1499');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '3281');

  await seedCheckoutCart(page, belowFreeShippingBoundaryCart);
  await selectCountry(page, 'US');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-subtotal-cents', '4950');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '699');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-tax-cents', '396');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '6045');

  await seedCheckoutCart(page, thresholdAfterDiscountCart);
  await selectCountry(page, 'US');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-subtotal-cents', '5500');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-discount-cents', '500');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-shipping-cents', '0');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-tax-cents', '400');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '5400');
});

test('TC-REG-008 guest order lookup does not leak order details', async ({ page }) => {
  await readyWithStorage(page, ordersUrl, ORDERS_STORAGE_KEY, canonicalOrders);

  await page.locator('#lookup-order-id').fill('ORD-C9670970');
  await page.locator('#lookup-email').fill('wrong@qaplayground.test');
  await page.locator('#shop-lookup-submit').click();
  await expect(page.locator('#shop-lookup-error')).toHaveAttribute('data-error-kind', 'email-mismatch');
  await expect(page.locator('#shop-order-detail')).toHaveCount(0);

  await page.locator('#lookup-email').fill('ada@qaplayground.test');
  await page.locator('#shop-lookup-submit').click();
  await expect(page.locator('#shop-order-detail')).toHaveAttribute('data-order-id', 'ORD-C9670970');
  await expect(page.locator('#shop-order-detail')).toHaveAttribute('data-order-lines', '2');
  await expect(page.locator('#shop-order-detail')).toHaveAttribute('data-order-subtotal-cents', '14150');
  await expect(page.locator('#shop-order-detail')).toHaveAttribute('data-order-total-cents', '12990');
  await expect(page.locator('#shop-order-detail')).toHaveAttribute('data-payment-method', 'transfer');
  await expect(page.locator('#shop-order-detail')).toHaveAttribute('data-payment-reference', 'TRF-C9670970');
});

test('TC-REG-009 cancellation window and reorder merge rules survive regression', async ({ page }) => {
  const orders = { orders: [canonicalOrderWithRemovedSku, paidOrder] };
  const existingCart = {
    items: [{ sku: 'SKU-1001', quantity: 98, unitPriceCents: 1650 }],
    couponCode: 'QAP-FFEC',
  };
  await ready(page, ordersUrl);
  await setStorageAndReload(page, ORDERS_STORAGE_KEY, orders);
  await page.evaluate(([key, value]) => localStorage.setItem(key, value), [CART_STORAGE_KEY, JSON.stringify(existingCart)]);

  await page.locator('#lookup-order-id').fill('ORD-PAID0001');
  await page.locator('#lookup-email').fill('ada@qaplayground.test');
  await page.locator('#shop-lookup-submit').click();
  await expect(page.locator('#shop-order-detail')).toHaveAttribute('data-cancellable', 'false');
  await expect(page.locator('#shop-cancel-order')).toHaveCount(0);

  await page.locator('#lookup-order-id').fill('ORD-C9670970');
  await page.locator('#shop-lookup-submit').click();
  await expect(page.locator('#shop-order-detail')).toHaveAttribute('data-cancellable', 'true');
  await page.locator('#shop-cancel-order').click();
  await expect(page.locator('#shop-order-detail')).toHaveAttribute('data-order-status', 'cancelled');
  await expect(page.locator('#shop-order-feedback')).toHaveAttribute('data-feedback', 'cancelled');

  await page.locator('#shop-reorder').click();
  await expect(page).toHaveURL(/\/playground\/ecommerce-flow(?:\/catalog-cart)?\/?\?seed=42/);
  const cart = await page.evaluate((key) => JSON.parse(localStorage.getItem(key) ?? '{}') as {
    items: { sku: string; quantity: number; unitPriceCents: number }[];
    couponCode: string | null;
  }, CART_STORAGE_KEY);
  expect(cart.couponCode).toBe('QAP-FFEC');
  expect(cart.items.find((item) => item.sku === 'SKU-1001')).toEqual({ sku: 'SKU-1001', quantity: 99, unitPriceCents: 1650 });
  expect(cart.items.find((item) => item.sku === 'SKU-1002')).toEqual({ sku: 'SKU-1002', quantity: 2, unitPriceCents: 6250 });
  expect(cart.items.find((item) => item.sku === 'SKU-REMOVED')).toBeUndefined();
});
