import { expect, type Page } from '@playwright/test';

export const CART_STORAGE_KEY = 'qap-ecommerce-cart-v1';
export const ORDERS_STORAGE_KEY = 'qap-ecommerce-orders-v1';

export const canonicalCart = {
  items: [
    { sku: 'SKU-1001', quantity: 1, unitPriceCents: 1650 },
    { sku: 'SKU-1002', quantity: 2, unitPriceCents: 6250 },
  ],
  couponCode: 'QAP-FFEC',
};

export const canonicalCartWithoutCoupon = {
  items: canonicalCart.items,
  couponCode: null,
};

export const smallCartWithoutCoupon = {
  items: [{ sku: 'SKU-1001', quantity: 1, unitPriceCents: 1650 }],
  couponCode: null,
};

export const belowFreeShippingBoundaryCart = {
  items: [{ sku: 'SKU-1001', quantity: 3, unitPriceCents: 1650 }],
  couponCode: null,
};

export const thresholdAfterDiscountCart = {
  items: [{ sku: 'SKU-1015', quantity: 2, unitPriceCents: 2750 }],
  couponCode: 'QAP-FIXED500',
};

export const canonicalOrders = {
  orders: [
    {
      id: 'ORD-C9670970',
      email: 'ada@qaplayground.test',
      seed: '42',
      lines: [
        { sku: 'SKU-1001', quantity: 1, unitPriceCents: 1650, lineTotalCents: 1650 },
        { sku: 'SKU-1002', quantity: 2, unitPriceCents: 6250, lineTotalCents: 12500 },
      ],
      totals: {
        itemCount: 3,
        subtotalCents: 14150,
        discountPercent: 15,
        discountCents: 2122,
        shippingCents: 0,
        taxCents: 962,
        totalCents: 12990,
        couponState: 'valid',
      },
      paymentMethod: 'transfer',
      status: 'pending-payment',
      paymentReference: 'TRF-C9670970',
    },
  ],
};

export const canonicalOrderWithRemovedSku = {
  ...canonicalOrders.orders[0],
  lines: [
    ...canonicalOrders.orders[0].lines,
    { sku: 'SKU-REMOVED', quantity: 1, unitPriceCents: 350, lineTotalCents: 350 },
  ],
  totals: {
    ...canonicalOrders.orders[0].totals,
    itemCount: 4,
    subtotalCents: 14500,
    discountCents: 2175,
    taxCents: 986,
    totalCents: 13311,
  },
};

export const paidOrder = {
  id: 'ORD-PAID0001',
  email: 'ada@qaplayground.test',
  seed: '42',
  lines: [{ sku: 'SKU-1003', quantity: 1, unitPriceCents: 900, lineTotalCents: 900 }],
  totals: {
    itemCount: 1,
    subtotalCents: 900,
    discountPercent: 0,
    discountCents: 0,
    shippingCents: 700,
    taxCents: 72,
    totalCents: 1672,
    couponState: 'none',
  },
  paymentMethod: 'card',
  status: 'paid',
  paymentReference: null,
};

export async function waitForHydration(page: Page): Promise<void> {
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  const cookieAccept = page.locator('#cookie-accept');
  if ((await cookieAccept.count()) > 0) await cookieAccept.click();
}

export async function ready(page: Page, path: string): Promise<void> {
  await page.goto(path, { waitUntil: 'domcontentloaded' });
  await waitForHydration(page);
}

export async function setStorageAndReload(page: Page, key: string, value: unknown): Promise<void> {
  const serialized = JSON.stringify(value);
  await page.evaluate(([storageKey, storageValue]) => localStorage.setItem(storageKey, storageValue), [key, serialized]);
  await page.reload({ waitUntil: 'domcontentloaded' });
  await waitForHydration(page);
}

export async function readyWithStorage(page: Page, path: string, key: string, value: unknown): Promise<void> {
  await ready(page, path);
  await setStorageAndReload(page, key, value);
}

export async function buildCanonicalCart(page: Page): Promise<void> {
  await page.locator('#shop-add-SKU-1001').click();
  await page.locator('#shop-add-SKU-1002').click();
  await page.locator('#shop-add-SKU-1002').click();
  await page.locator('#shop-coupon-input').fill('QAP-FFEC');
  await page.locator('#shop-coupon-apply').click();
  await expect(page.locator('#shop-cart-totals')).toHaveAttribute('data-total-cents', '12990');
}

export async function applyCheckoutCoupon(page: Page, coupon: string): Promise<void> {
  await page.locator('#shop-checkout-coupon-input').fill(coupon);
  await page.locator('#shop-checkout-coupon-apply').click();
}

export async function selectCountry(page: Page, country: string): Promise<void> {
  await page.locator('#ship-country').selectOption(country);
}
