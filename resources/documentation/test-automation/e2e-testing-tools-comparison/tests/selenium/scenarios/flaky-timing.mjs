import { acceptCookies, waitLocated, By } from '../lib/browser.mjs';

export const name = 'flaky-timing';
export const url = 'https://qapractices.com/playground/flaky-elements/timing/?seed=42';

async function visibleExists(driver, css) {
  const elements = await driver.findElements(By.css(css));
  if (elements.length === 0) return false;
  try {
    return await elements[0].isDisplayed();
  } catch {
    return false;
  }
}

export async function run(driver) {
  await driver.get(url);
  await waitLocated(driver, '#playground-scenario-host[data-client-ready="true"]', 15000);
  await acceptCookies(driver);

  for (let attempt = 0; attempt < 8; attempt += 1) {
    const wins = Number(await driver.findElement(By.css('#flaky-race-count')).getText());
    if (wins >= 2) break;
    const saveButton = await driver.findElement(By.css('#flaky-race-save'));
    await saveButton.click();
    await driver.wait(async () => saveButton.isEnabled(), 5000);
  }
  await driver.wait(async () => Number(await driver.findElement(By.css('#flaky-race-count')).getText()) === 2, 5000);
  await driver.wait(async () => visibleExists(driver, '#flaky-race-done'), 5000);

  await driver.findElement(By.css('#flaky-anim-show')).click();
  await driver.wait(async () => (await driver.findElements(By.css('#flaky-anim-btn[data-settled="true"]'))).length > 0, 8000);
  await driver.findElement(By.css('#flaky-anim-btn')).click();
  await driver.wait(async () => visibleExists(driver, '#flaky-anim-done'), 8000);

  await driver.findElement(By.css('#flaky-cls-arm')).click();
  await driver.wait(async () => (await driver.findElements(By.css('#flaky-cls-btn[data-cls-phase="settled"]'))).length > 0, 8000);
  await driver.findElement(By.css('#flaky-cls-btn')).click();

  await driver.findElement(By.css('#flaky-debounce-input')).sendKeys('query');
  await driver.wait(async () => visibleExists(driver, '#flaky-debounce-results'), 8000);

  await driver.findElement(By.css('#flaky-neg-submit')).click();
  await driver.wait(async () => (await driver.findElements(By.css('#flaky-neg-state[data-neg-phase="resolved"]'))).length > 0, 8000);
}
