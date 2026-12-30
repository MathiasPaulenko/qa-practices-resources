import { expect, test } from '@playwright/test';

const URL = 'https://qapractices.com/playground/ecommerce-flow/catalog-cart/?seed=42';

async function acceptCookies(page) {
  const button = page.locator('#cookie-accept');
  if ((await button.count()) > 0) await button.click();
}

test('seeded checkout recovers from a declined card', async ({ page }) => {
  await page.goto(URL);
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  await acceptCookies(page);

  await page.click('#shop-add-SKU-1001');
  await page.click('#shop-add-SKU-1002');
  const qty = page.locator('#shop-qty-SKU-1002');
  await qty.fill('2');
  await qty.press('Tab');
  await page.fill('#shop-coupon-input', 'QAP-FFEC');
  await page.click('#shop-coupon-apply');
  await expect(page.locator('#shop-cart')).toHaveAttribute('data-cart-count', '3');
  await expect(page.locator('#shop-cart-totals')).toHaveAttribute('data-subtotal-cents', '14150');
  await expect(page.locator('#shop-cart-totals')).toHaveAttribute('data-total-cents', '12990');

  await page.reload();
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  await expect(page.locator('#shop-cart')).toHaveAttribute('data-cart-count', '3');

  await page.click('#shop-checkout-button');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-step', 'shipping');
  await page.click('#shop-continue-payment');
  await expect(page.locator('#shop-shipping-errors')).toHaveAttribute('data-error-count', '6');
  await page.fill('#ship-full-name', 'Ada Lovelace');
  await page.fill('#ship-email', 'ada@qaplayground.test');
  await page.fill('#ship-address', '12 Test Street');
  await page.fill('#ship-city', 'Montevideo');
  await page.fill('#ship-zip', '11200');
  await page.selectOption('#ship-country', 'UY');
  await page.click('#shop-continue-payment');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-step', 'payment');
  await page.fill('#pay-card-name', 'Ada Lovelace');
  await page.fill('#pay-card-number', '4000 0000 0000 0002');
  await page.fill('#pay-expiry', '12/30');
  await page.fill('#pay-cvc', '123');
  await page.click('#shop-place-order');
  await expect(page.locator('#shop-payment-result')).toHaveAttribute('data-result-code', 'card-declined');
  await page.fill('#pay-card-number', '4242 4242 4242 4242');
  await page.click('#shop-place-order');
  await expect(page.locator('#shop-confirmation')).toHaveAttribute('data-order-id', 'ORD-C9670970');
  await expect(page.locator('#shop-checkout')).toHaveAttribute('data-total-cents', '12990');
});
