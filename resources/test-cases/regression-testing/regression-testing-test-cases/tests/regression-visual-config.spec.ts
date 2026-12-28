import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type Page } from '@playwright/test';
import { ready } from './helpers';

function sha256(buffer: Buffer): string {
  return createHash('sha256').update(buffer).digest('hex');
}

// canonical evidence lives in evidence/; reproduction runs write to runs/<timestamp>/evidence
// unless EVIDENCE_WRITE_CANONICAL=1 explicitly requests the maintenance overwrite
const runStamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\..+$/, '');

function evidenceDirectory(): string {
  if (process.env.EVIDENCE_WRITE_CANONICAL === '1') return join(process.cwd(), 'evidence');
  return join(process.cwd(), 'runs', runStamp, 'evidence');
}

function writeEvidence(patch: Record<string, unknown>): void {
  const directory = evidenceDirectory();
  mkdirSync(directory, { recursive: true });
  const file = join(directory, 'visual-config-evidence.json');
  const current = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) as Record<string, unknown> : {};
  writeFileSync(file, `${JSON.stringify({ ...current, ...patch }, null, 2)}\n`, 'utf8');
}

async function captureLayout(page: Page, seed: 'baseline' | 'variant' | '475'): Promise<{ oracle: string; count: string; bytes: Buffer }> {
  await ready(page, `/playground/visual-regression/layout?seed=${seed}`);
  const lab = page.locator('#vr-layout-lab');
  await expect(lab).toHaveAttribute('data-seed', seed);
  const oracle = (await lab.getAttribute('data-visual-mutations')) ?? '';
  const count = (await lab.getAttribute('data-mutation-count')) ?? '';
  const bytes = await page.locator('#vr-layout-page').screenshot();
  return { oracle, count, bytes };
}

test('TC-REG-010 visual baseline and variant differ only in oracle mutations', async ({ page }) => {
  const first = await captureLayout(page, 'baseline');
  const repeat = await captureLayout(page, 'baseline');
  const variant = await captureLayout(page, 'variant');
  const negativeControl = await captureLayout(page, '475');
  const negativeControlRepeat = await captureLayout(page, '475');

  expect(first.oracle).toBe('button-shift,hero-shift,avatar-resize');
  expect(first.count).toBe('3');
  expect(variant.oracle).toBe('button-shift,avatar-resize');
  expect(variant.count).toBe('2');
  expect(negativeControl.oracle).toBe('');
  expect(negativeControl.count).toBe('0');
  expect(repeat.bytes.equals(first.bytes)).toBe(true);
  expect(negativeControlRepeat.bytes.equals(negativeControl.bytes)).toBe(true);
  expect(variant.bytes.equals(first.bytes)).toBe(false);
  expect(negativeControl.bytes.equals(first.bytes)).toBe(false);

  writeEvidence({
    layoutVisualRegression: {
      baselineSeed: 'baseline',
      variantSeed: 'variant',
      baselineOracle: first.oracle,
      baselineMutationCount: Number(first.count),
      variantOracle: variant.oracle,
      variantMutationCount: Number(variant.count),
      negativeControlSeed: '475',
      negativeControlOracle: negativeControl.oracle,
      negativeControlMutationCount: Number(negativeControl.count),
      negativeControlSha256: sha256(negativeControl.bytes),
      negativeControlRepeatByteIdentical: true,
      baselineRepeatByteIdentical: true,
      baselineVariantByteDifferent: true,
      baselineSha256: sha256(first.bytes),
      variantSha256: sha256(variant.bytes),
      baselineBytes: first.bytes.length,
      variantBytes: variant.bytes.length,
    },
  });
});

test('TC-REG-011 environment noise and configuration drift stay separated from product regressions', async ({ page }) => {
  await ready(page, '/playground/visual-regression/false-positives?seed=42');
  const lab = page.locator('#vr-fp-lab');
  await expect(lab).toHaveAttribute('data-seed', '42');
  const oracle = (await lab.getAttribute('data-visual-mutations')) ?? '';
  const unstableRegions = await page.locator('[data-unstable-region]').evaluateAll((elements) =>
    elements.map((element) => element.getAttribute('data-unstable-region')).filter((value): value is string => Boolean(value)),
  );
  expect(oracle).toBe('logo-nudge,badge-shape');
  expect(unstableRegions).toEqual(['clock', 'counter', 'chart', 'loading']);

  const visualPage = page.locator('#vr-fp-page');
  const stableRegion = page.locator('#vr-fp-stable');
  const firstClock = (await page.locator('#vr-fp-clock').textContent()) ?? '';
  const fullBefore = await visualPage.screenshot();
  const stableBefore = await stableRegion.screenshot();
  await expect(page.locator('#vr-fp-clock')).not.toHaveText(firstClock);
  const fullAfter = await visualPage.screenshot();
  const stableAfter = await stableRegion.screenshot();

  expect(fullAfter.equals(fullBefore)).toBe(false);
  expect(stableAfter.equals(stableBefore)).toBe(true);

  await page.locator('#vr-fp-freeze').click();
  await expect(page.locator('#vr-fp-freeze')).toHaveAttribute('data-frozen', 'true');
  const frozenFirst = await visualPage.screenshot();
  const frozenRepeat = await visualPage.screenshot();
  expect(frozenRepeat.equals(frozenFirst)).toBe(true);

  async function stockProbe(stockMode: 'limited' | 'unlimited'): Promise<{ price: string; effectiveStock: string }> {
    await ready(page, `/playground/ecommerce-flow/catalog-cart?seed=42&stock=${stockMode}`);
    const product = page.locator('#shop-product-SKU-1001');
    return {
      price: (await product.getAttribute('data-price-cents')) ?? '',
      effectiveStock: (await product.getAttribute('data-effective-stock')) ?? '',
    };
  }

  const limited = await stockProbe('limited');
  const unlimited = await stockProbe('unlimited');
  expect(limited.price).toBe('1650');
  expect(unlimited.price).toBe('1650');
  expect(limited.effectiveStock).toBe('18');
  expect(unlimited.effectiveStock).toBe('99');

  writeEvidence({
    environmentAndFalsePositives: {
      falsePositiveSeed: '42',
      oracle,
      unstableRegions,
      unfrozenFullCapturesDiffer: true,
      stableRegionByteIdentical: true,
      frozenRepeatByteIdentical: true,
      limitedStockProbe: limited,
      unlimitedStockProbe: unlimited,
    },
  });
});
