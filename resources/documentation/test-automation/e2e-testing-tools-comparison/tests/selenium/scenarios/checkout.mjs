import { acceptCookies, waitLocated, By, Key } from '../lib/browser.mjs';

export const name = 'checkout';
export const url = 'https://qapractices.com/playground/ecommerce-flow/catalog-cart/?seed=42';

export async function run(driver) {
  await driver.get(url);
  await waitLocated(driver, '#playground-scenario-host[data-client-ready="true"]', 15000);
  await driver.executeScript('localStorage.clear()');
  await driver.navigate().refresh();
  await waitLocated(driver, '#playground-scenario-host[data-client-ready="true"]', 15000);
  await acceptCookies(driver);

  await driver.findElement(By.css('#shop-add-SKU-1001')).click();
  await driver.findElement(By.css('#shop-add-SKU-1002')).click();
  const qty = await waitLocated(driver, '#shop-qty-SKU-1002', 5000);
  await qty.sendKeys(Key.chord(Key.CONTROL, 'a'), '2', Key.TAB);
  await driver.findElement(By.css('#shop-coupon-input')).sendKeys('QAP-FFEC');
  await driver.findElement(By.css('#shop-coupon-apply')).click();
  await driver.wait(async () => (await driver.findElement(By.css('#shop-cart')).getAttribute('data-cart-count')) === '3', 8000);
  const totals = await driver.findElement(By.css('#shop-cart-totals'));
  if ((await totals.getAttribute('data-subtotal-cents')) !== '14150') throw new Error('wrong subtotal');
  if ((await totals.getAttribute('data-total-cents')) !== '12990') throw new Error('wrong total');

  await driver.navigate().refresh();
  await waitLocated(driver, '#playground-scenario-host[data-client-ready="true"]', 15000);
  await driver.wait(async () => (await driver.findElement(By.css('#shop-cart')).getAttribute('data-cart-count')) === '3', 8000);

  await driver.findElement(By.css('#shop-checkout-button')).click();
  await waitLocated(driver, '#shop-checkout[data-step="shipping"]');
  await driver.findElement(By.css('#shop-continue-payment')).click();
  await waitLocated(driver, '#shop-shipping-errors[data-error-count="6"]');
  await driver.findElement(By.css('#ship-full-name')).sendKeys('Ada Lovelace');
  await driver.findElement(By.css('#ship-email')).sendKeys('ada@qaplayground.test');
  await driver.findElement(By.css('#ship-address')).sendKeys('12 Test Street');
  await driver.findElement(By.css('#ship-city')).sendKeys('Montevideo');
  await driver.findElement(By.css('#ship-zip')).sendKeys('11200');
  await driver.findElement(By.css('#ship-country option[value=UY]')).click();
  await driver.findElement(By.css('#shop-continue-payment')).click();
  await waitLocated(driver, '#shop-checkout[data-step="payment"]');
  await driver.findElement(By.css('#pay-card-name')).sendKeys('Ada Lovelace');
  await driver.findElement(By.css('#pay-card-number')).sendKeys('4000 0000 0000 0002');
  await driver.findElement(By.css('#pay-expiry')).sendKeys('12/30');
  await driver.findElement(By.css('#pay-cvc')).sendKeys('123');
  await driver.findElement(By.css('#shop-place-order')).click();
  await waitLocated(driver, '#shop-payment-result[data-result-code="card-declined"]');
  const retryCardNumber = await driver.findElement(By.css('#pay-card-number'));
  await retryCardNumber.clear();
  await retryCardNumber.sendKeys('4242 4242 4242 4242');
  await driver.findElement(By.css('#shop-place-order')).click();
  await waitLocated(driver, '#shop-confirmation[data-order-id="ORD-C9670970"]');
  await waitLocated(driver, '#shop-checkout[data-total-cents="12990"]');
}
