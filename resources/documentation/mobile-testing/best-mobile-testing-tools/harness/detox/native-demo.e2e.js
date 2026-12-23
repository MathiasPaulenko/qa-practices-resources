describe('FrontRow native demo benchmark flow', () => {
  beforeAll(async () => {
    await device.launchApp({ delete: true });
  });

  it('opens the native screen, increments twice and closes it', async () => {
    await waitFor(element(by.id('screen.events')))
      .toBeVisible()
      .withTimeout(20000);

    await element(by.id('tab.debug')).tap();
    await expect(element(by.id('screen.debug'))).toBeVisible();

    await waitFor(element(by.id('debug.openNativeDemo')))
      .toBeVisible()
      .whileElement(by.id('screen.debug'))
      .scroll(300, 'down');
    await element(by.id('debug.openNativeDemo')).tap();

    await expect(element(by.id('nativeDemo.incrementButton'))).toBeVisible();
    await expect(element(by.id('nativeDemo.counter'))).toHaveText('0');

    await element(by.id('nativeDemo.incrementButton')).tap();
    await element(by.id('nativeDemo.incrementButton')).tap();
    await expect(element(by.id('nativeDemo.counter'))).toHaveText('2');

    await element(by.id('nativeDemo.closeButton')).tap();
    await expect(element(by.id('screen.debug'))).toBeVisible();
  });
});
