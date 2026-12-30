import { createRequire } from 'node:module';
import { acceptCookies, waitLocated, By } from '../lib/browser.mjs';

const require = createRequire(import.meta.url);
const { Network } = require('selenium-webdriver/bidi/generated/network.js');

export const name = 'network-interception';
export const url = 'https://qapractices.com/playground/network/rest-crud/?seed=42';
export const requiresBidi = true;

async function prepare(driver, targetUrl = url) {
  await driver.get(targetUrl);
  await waitLocated(driver, '#playground-scenario-host[data-client-ready="true"]', 15000);
  await acceptCookies(driver);
  await waitLocated(driver, '#net-rest-crud[data-sw-state="active"]', 10000);
  const lifecycle = await driver.findElement(By.css('#net-rest-crud')).getAttribute('data-sw-lifecycle');
  if (lifecycle === 'uncontrolled-reload-required') {
    await driver.findElement(By.css('#net-reload-controlled')).click();
    await waitLocated(driver, '#net-rest-crud[data-sw-lifecycle="controlled"]', 10000);
  }
}

export async function run(driver) {
  const network = await Network.create(driver);
  let injected = false;
  await network.addCallback({ method: 'network.beforeRequestSent' }, async (params) => {
    if (!params.isBlocked || !params.request.url.includes('/playground/network/api/items')) return;
    await network.provideResponse({
      request: params.request.request,
      statusCode: 503,
      reasonPhrase: 'Service Unavailable',
      headers: [
        { name: 'content-type', value: { type: 'string', value: 'application/json' } },
        { name: 'x-injected-by', value: { type: 'string', value: 'selenium-bidi-test' } }
      ],
      body: { type: 'string', value: JSON.stringify({ status: 503, error: { code: 'injected-by-test' } }) }
    });
    injected = true;
  });
  await network.addIntercept({
    phases: ['beforeRequestSent'],
    urlPatterns: [{ type: 'pattern', protocol: 'https', hostname: 'qapractices.com', pathname: '/playground/network/api/items' }]
  });

  await prepare(driver);
  await prepare(driver, `${url}&injectable=1`);
  await driver.findElement(By.css('#net-items-refresh')).click();
  await driver.wait(async () => {
    const lastRequest = await driver.findElement(By.css('#net-rest-crud')).getAttribute('data-last-request');
    return lastRequest.includes('503');
  }, 10000);
  if (!injected) throw new Error('BiDi intercept did not provide the 503 response');
}
