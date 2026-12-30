import { acceptCookies, waitLocated, By } from '../lib/browser.mjs';

export const name = 'iframes';
export const url = 'https://qapractices.com/playground/iframes/multiple/?seed=42';

async function fillField(driver, field, inputId, value) {
  const frame = await driver.findElement(By.css(`iframe[data-frame-field="${field}"]`));
  await driver.switchTo().frame(frame);
  const input = await waitLocated(driver, inputId, 5000);
  await input.sendKeys(value);
  await driver.switchTo().defaultContent();
}

export async function run(driver) {
  await driver.get(url);
  await waitLocated(driver, '#playground-scenario-host[data-client-ready="true"]', 15000);
  await acceptCookies(driver);
  await driver.wait(async () => (await driver.findElements(By.css('#payment-form iframe'))).length === 4, 8000);

  await fillField(driver, 'number', '#number-input', '4242424242424242');
  await fillField(driver, 'expiry', '#expiry-input', '1230');
  await fillField(driver, 'cvc', '#cvc-input', '123');

  await waitLocated(driver, '#payment-form[data-number-valid="true"]', 8000);
  await waitLocated(driver, '#payment-form[data-expiry-valid="true"]', 8000);
  await waitLocated(driver, '#payment-form[data-cvc-valid="true"]', 8000);
  await waitLocated(driver, '#payment-event-log[data-event-count="3"]', 8000);

  await driver.findElement(By.css('#payment-name-input')).sendKeys('Ada Lovelace');
  await driver.findElement(By.css('#payment-pay-button')).click();
  await waitLocated(driver, '#payment-result[data-state="paid"]', 8000);
}
