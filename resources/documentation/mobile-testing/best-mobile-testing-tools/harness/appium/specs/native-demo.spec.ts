import { expect } from '@wdio/globals';

import { scrollDownUntilId, tapId, textOfId, waitForId } from './helpers';

describe('FrontRow native demo benchmark flow', () => {
  it('opens the native screen, increments twice and closes it', async () => {
    await waitForId('screen.events', 20_000);

    await tapId('tab.debug');
    await waitForId('screen.debug');

    await scrollDownUntilId('debug.openNativeDemo');
    await tapId('debug.openNativeDemo');

    await waitForId('nativeDemo.incrementButton', 5_000);
    expect(await textOfId('nativeDemo.counter')).toBe('0');

    await tapId('nativeDemo.incrementButton');
    await tapId('nativeDemo.incrementButton');
    expect(await textOfId('nativeDemo.counter')).toBe('2');

    await tapId('nativeDemo.closeButton');
    await waitForId('screen.debug');
  });
});
