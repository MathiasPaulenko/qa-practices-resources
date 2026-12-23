import { browser, $ } from '@wdio/globals';

export function byId(id: string) {
  return $(`~${id}`);
}

export async function waitForId(id: string, timeoutMs = 10_000): Promise<void> {
  await byId(id).waitForDisplayed({ timeout: timeoutMs });
}

export async function tapId(id: string): Promise<void> {
  await waitForId(id);
  await byId(id).click();
}

export async function textOfId(id: string): Promise<string> {
  await waitForId(id);
  return byId(id).getText();
}

export async function scrollDownUntilId(id: string, maxSwipes = 8): Promise<void> {
  for (let attempt = 0; attempt < maxSwipes; attempt += 1) {
    if (await byId(id).isDisplayed()) {
      return;
    }
    const platform = (browser.capabilities as { platformName?: string }).platformName;
    if (platform === 'Android') {
      await browser.execute('mobile: scrollGesture', {
        left: 100,
        top: 500,
        width: 800,
        height: 1000,
        direction: 'down',
        percent: 0.8,
      });
    } else {
      await browser.execute('mobile: scroll', { direction: 'down' });
    }
  }
  await waitForId(id, 500);
}
