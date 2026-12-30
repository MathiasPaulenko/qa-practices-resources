import chrome from 'selenium-webdriver/chrome.js';
import { Builder, By, Key, until } from 'selenium-webdriver';

export async function createDriver({ bidi = false } = {}) {
  const options = new chrome.Options().addArguments(
    '--headless=new',
    '--disable-gpu',
    '--window-size=1366,900',
    '--disable-dev-shm-usage'
  );
  if (bidi) options.enableBidi();
  return new Builder().forBrowser('chrome').setChromeOptions(options).build();
}

export async function acceptCookies(driver) {
  const buttons = await driver.findElements(By.css('#cookie-accept'));
  if (buttons.length > 0) await buttons[0].click();
}

export async function waitLocated(driver, css, timeout = 10000) {
  return driver.wait(until.elementLocated(By.css(css)), timeout);
}

export async function waitFor(driver, predicate, timeout = 10000) {
  return driver.wait(predicate, timeout);
}

export { By, Key, until };
