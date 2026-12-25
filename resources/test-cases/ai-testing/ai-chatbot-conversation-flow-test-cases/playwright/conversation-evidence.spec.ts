import { expect, test, type Locator, type Page } from '@playwright/test';

const CONVERSATION_PATH = '/playground/llm-chat/conversation?seed=42';

async function gotoWithRetry(page: Page, path: string) {
  for (let attempt = 1; attempt <= 3; attempt += 1) {
    try {
      await page.goto(path);
      return;
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      if (!message.includes('ERR_NETWORK_CHANGED') || attempt === 3) throw error;
      await page.waitForTimeout(1_000);
    }
  }
}

async function ready(page: Page) {
  await gotoWithRetry(page, CONVERSATION_PATH);
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  if ((await page.locator('#cookie-accept').count()) > 0) {
    await page.locator('#cookie-accept').click();
  }
  await expect(page.locator('#chat')).toBeVisible();
  await expect(page.locator('#chat-input')).toBeVisible();
}

async function sendMessage(page: Page, text: string): Promise<Locator> {
  const before = await page.locator('[data-role="assistant"]').count();
  await page.fill('#chat-input', text);
  await page.click('#chat-send');
  const assistant = page.locator('[data-role="assistant"]').nth(before);
  await expect(assistant).toHaveAttribute('data-streaming', 'done');
  return assistant;
}

test('cross-turn recall quotes the first question and exposes memory refs', async ({ page }) => {
  await ready(page);

  const firstQuestion = 'What makes a test flaky in a chatbot conversation?';
  await sendMessage(page, firstQuestion);
  const firstUserId = await page.locator('[data-role="user"]').first().getAttribute('data-message-id');
  expect(firstUserId).toBeTruthy();

  const recall = await sendMessage(page, 'What did I ask first?');
  await expect(recall).toContainText(firstQuestion);
  await expect(recall).toHaveAttribute('data-context-turns', '2');

  const refs = (await recall.getAttribute('data-memory-refs')) ?? '';
  expect(refs.split(/\s+/).filter(Boolean)).toHaveLength(2);
  expect(refs).toContain(firstUserId as string);
  await expect(page.locator('#chat-context-value')).toHaveText('2');
  await expect(page.locator('#chat-refs-value')).toHaveText(refs);
});

test('ordinary follow-ups accumulate context turns instead of resetting memory', async ({ page }) => {
  await ready(page);

  await sendMessage(page, 'What makes a test flaky?');
  const followUp = await sendMessage(page, 'How do I choose a stable locator?');

  await expect(followUp).toHaveAttribute('data-context-turns', '2');
  const refs = ((await followUp.getAttribute('data-memory-refs')) ?? '').split(/\s+/).filter(Boolean);
  expect(refs).toHaveLength(2);
  await expect(page.locator('#chat')).toHaveAttribute('data-user-turns', '2');
  await expect(page.locator('#chat-count-value')).toHaveText('4');
});

test('editing an early turn truncates downstream context and rewrites recall', async ({ page }) => {
  await ready(page);

  const original = 'What makes a test flaky in production?';
  const replacement = 'How do locator retries work in a chat widget?';
  await sendMessage(page, original);
  await sendMessage(page, 'How do I choose a stable locator?');
  await expect(page.locator('#chat')).toHaveAttribute('data-message-count', '4');

  await page.click('#chat-edit-m-1');
  await page.fill('#chat-edit-input-m-1', replacement);
  await page.click('#chat-edit-save-m-1');

  const replacementAnswer = page.locator('[data-role="assistant"]').first();
  await expect(replacementAnswer).toHaveAttribute('data-streaming', 'done');
  await expect(page.locator('#chat')).toHaveAttribute('data-message-count', '2');
  await expect(page.locator('#chat-message-m-2')).toHaveCount(0);
  await expect(replacementAnswer).toHaveAttribute('data-memory-refs', 'm-1');

  const recall = await sendMessage(page, 'What did I ask first?');
  await expect(recall).toContainText(replacement);
  await expect(recall).not.toContainText(original);
});

test('seed 42 keeps the first answer contract deterministic across fresh sessions', async ({ page }) => {
  await ready(page);
  const question = 'What makes a test flaky?';
  const first = await sendMessage(page, question);
  const firstChars = await first.getAttribute('data-char-count');
  const firstTotal = await first.getAttribute('data-total-chars');
  const firstText = await first.innerText();

  await page.goto(CONVERSATION_PATH);
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  const second = await sendMessage(page, question);

  expect(await second.innerText()).toBe(firstText);
  expect(await second.getAttribute('data-char-count')).toBe(firstChars);
  expect(await second.getAttribute('data-total-chars')).toBe(firstTotal);
  expect(firstChars).not.toBe('0');

  await page.goto('/playground/llm-chat/conversation?seed=43');
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  const differentSeed = await sendMessage(page, question);
  const differentSeedText = await differentSeed.innerText();
  expect(differentSeedText).not.toBe(firstText);
  expect(differentSeedText).toContain('seed 43');
});
