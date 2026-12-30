import { expect, test } from '@playwright/test';

const URL = 'https://qapractices.com/playground/iframes/multiple/?seed=42';

test('fills a payment form split across sibling frames', async ({ page }) => {
  await page.goto(URL);
  await page.waitForSelector('#playground-scenario-host[data-client-ready=true]');
  const cookie = page.locator('#cookie-accept');
  if ((await cookie.count()) > 0) await cookie.click();

  await expect(page.locator('#payment-form iframe')).toHaveCount(4);
  await page.frameLocator('iframe[data-frame-field="number"]').locator('#number-input').fill('4242424242424242');
  await page.frameLocator('iframe[data-frame-field="expiry"]').locator('#expiry-input').fill('1230');
  await page.frameLocator('iframe[data-frame-field="cvc"]').locator('#cvc-input').fill('123');
  await expect(page.locator('#payment-form')).toHaveAttribute('data-number-valid', 'true');
  await expect(page.locator('#payment-form')).toHaveAttribute('data-expiry-valid', 'true');
  await expect(page.locator('#payment-form')).toHaveAttribute('data-cvc-valid', 'true');
  await expect(page.locator('#payment-event-log')).toHaveAttribute('data-event-count', '3');
  await page.locator('#payment-name-input').fill('Ada Lovelace');
  await page.locator('#payment-pay-button').click();
  await expect(page.locator('#payment-result')).toHaveAttribute('data-state', 'paid');
});
