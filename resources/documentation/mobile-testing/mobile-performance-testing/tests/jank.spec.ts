// tests/jank.spec.ts — frame timing via requestAnimationFrame deltas.
// rAF deltas measure real frame time in Chrome and Android WebView.
// PerformanceObserver does not expose a 'frame' entry type, so don't use it here.
import { test, expect } from '@playwright/test';

// Placeholder: replace with your staging URL.
const TARGET_URL = process.env.PERF_TARGET_URL ?? 'https://staging.your-app.dev/feed';

test('scroll feed — no jank > 16ms', async ({ page }) => {
  await page.goto(TARGET_URL);

  // Keep scrolling while frames are counted so the workload isn't idle.
  const frameTimings = await page.evaluate(() => {
    return new Promise<number[]>(resolve => {
      const frames: number[] = [];
      let last: number | undefined;
      const tick = (now: number) => {
        if (last !== undefined) frames.push(now - last);
        last = now;
        if (frames.length < 120) {
          window.scrollBy(0, 40);
          requestAnimationFrame(tick);
        } else {
          resolve(frames);
        }
      };
      requestAnimationFrame(tick);
    });
  });

  const p95 = frameTimings.sort((a, b) => a - b)[Math.floor(frameTimings.length * 0.95)];
  console.log(JSON.stringify({ metric: 'frame_p95_ms', value: p95 }));

  expect(p95).toBeLessThan(16.67);
});
