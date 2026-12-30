import { acceptCookies, waitLocated, By } from '../lib/browser.mjs';

export const name = 'network';
export const url = 'https://qapractices.com/playground/network/rest-crud/?seed=42';

export async function run(driver) {
  await driver.get(url);
  await waitLocated(driver, '#playground-scenario-host[data-client-ready="true"]', 15000);
  await acceptCookies(driver);
  await waitLocated(driver, '#net-rest-crud[data-sw-state="active"]', 10000);
  const lifecycle = await driver.findElement(By.css('#net-rest-crud')).getAttribute('data-sw-lifecycle');
  if (lifecycle === 'uncontrolled-reload-required') {
    await driver.findElement(By.css('#net-reload-controlled')).click();
    await waitLocated(driver, '#net-rest-crud[data-sw-lifecycle="controlled"]', 10000);
  }
  await driver.findElement(By.css('#net-items-refresh')).click();
  await driver.wait(async () => (await driver.findElement(By.css('#net-rest-crud')).getAttribute('data-items-count')) === '23', 10000);
  await driver.wait(async () => (await driver.findElement(By.css('#net-rest-crud')).getAttribute('data-pending-requests')) === '0', 10000);
}
