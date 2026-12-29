import { expect, test, type Locator, type Page } from '@playwright/test';

const CONTENTEDITABLE_PATH = '/playground/editor/contenteditable/?seed=42';
const PASTE_PATH = '/playground/editor/paste/?seed=42';
const CLIPBOARD_PATH = '/playground/editor/clipboard/?seed=42';

type EditorSegment = {
  text: string;
  marks: string[];
};

type EditorBlock = {
  type: string;
  ordered: boolean;
  text: string;
  segments: EditorSegment[];
};

type EditorState = {
  blocks: EditorBlock[];
  plainText: string;
  chars: number;
  words: number;
  boldChars: number;
  italicChars: number;
  listItems: number;
  revision: number;
  targetFormat: string;
  targetPresent: boolean;
};

async function gotoScenario(page: Page, path: string) {
  await page.goto(path, { waitUntil: 'domcontentloaded' });
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  if ((await page.locator('#cookie-accept').count()) > 0) {
    await page.locator('#cookie-accept').click();
  }
}

async function editorState(locator: Locator): Promise<EditorState> {
  const raw = await locator.getAttribute('data-editor-state');
  expect(raw).toBeTruthy();
  return JSON.parse(raw as string) as EditorState;
}

async function pasteHtml(page: Page, selector: string, html: string, text: string) {
  await page.locator(selector).evaluate((element, payload) => {
    const data = new DataTransfer();
    data.setData('text/html', payload.html);
    data.setData('text/plain', payload.text);
    element.dispatchEvent(new ClipboardEvent('paste', {
      clipboardData: data,
      bubbles: true,
      cancelable: true,
    }));
  }, { html, text });
}

function plainTextFromHtml(html: string): string {
  return html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
}

test.describe('rich text editor live playground oracles', () => {
  test('seed 42 formats the target word and exposes it in serialized state', async ({ page }) => {
    await gotoScenario(page, CONTENTEDITABLE_PATH);
    const lab = page.locator('#ed-basic');
    await expect(lab).toHaveAttribute('data-target-word', 'release');

    await page.locator('#ed-select-target').click();
    await expect(lab).toHaveAttribute('data-selection-text', 'release');
    await page.locator('#ed-bold').click();

    await expect.poll(async () => (await editorState(lab)).targetFormat).toBe('bold');
    await expect(lab).toHaveAttribute('data-target-format', 'bold');
    const state = await editorState(lab);
    expect(state.revision).toBe(1);
    expect(state.boldChars).toBe('release'.length);
    expect(state.blocks.some((block) => block.segments.some((segment) => (
      segment.text === 'release' && segment.marks.includes('bold')
    )))).toBe(true);
  });

  test('seeded paste strips active markup differently in sanitize and preserve lanes', async ({ page }) => {
    await gotoScenario(page, PASTE_PATH);
    const lab = page.locator('#ed-paste-lab');
    const payload = page.locator('#ed-paste-payload');
    const html = await payload.getAttribute('data-html');
    expect(html).toBeTruthy();
    expect(html).toContain('PST-BB3D');
    const text = plainTextFromHtml(html as string);

    await pasteHtml(page, '#ed-paste-sanitize', html as string, text);
    await pasteHtml(page, '#ed-paste-preserve', html as string, text);

    await expect(lab).toHaveAttribute('data-paste-count', '2');
    await expect(lab).toHaveAttribute('data-last-stripped-tags', '1');

    const sanitize = await editorState(page.locator('#ed-paste-sanitize'));
    expect(sanitize.plainText).toContain('PST-BB3D');
    expect(sanitize.boldChars).toBe(0);
    expect(sanitize.italicChars).toBe(0);
    expect(sanitize.listItems).toBe(0);

    const preserve = await editorState(page.locator('#ed-paste-preserve'));
    expect(preserve.plainText).toContain('PST-BB3D');
    expect(preserve.boldChars).toBe(16);
    expect(preserve.italicChars).toBe(9);
    expect(preserve.listItems).toBe(2);
    await expect.poll(async () => page.evaluate(() => (
      window as unknown as { qapPasteAttack?: boolean }
    ).qapPasteAttack)).toBeUndefined();

    const wordHtml = '<div class="MsoNormal"><p class="MsoNormal"><b>WORDFIX</b><o:p></o:p></p><script>window.qapPasteAttack=1</script></div>';
    await pasteHtml(page, '#ed-paste-preserve', wordHtml, 'WORDFIX');
    await expect(lab).toHaveAttribute('data-paste-count', '3');
    await expect.poll(async () => Number(await lab.getAttribute('data-last-stripped-tags'))).toBeGreaterThan(0);

    const afterWordPaste = await editorState(page.locator('#ed-paste-preserve'));
    expect(afterWordPaste.plainText).toContain('WORDFIX');
    expect(`${afterWordPaste.plainText}\n${await page.locator('#ed-paste-preserve').innerHTML()}`).not.toMatch(/<script|mso-|<o:p|onerror|qapPasteAttack/i);
    await expect.poll(async () => page.evaluate(() => (
      window as unknown as { qapPasteAttack?: boolean }
    ).qapPasteAttack)).toBeUndefined();
  });

  test('undo and redo cross the paste boundary without resurrecting dirty markup', async ({ page }) => {
    await gotoScenario(page, PASTE_PATH);
    const preserveEditor = page.locator('#ed-paste-preserve');
    const initial = await editorState(preserveEditor);
    const html = (await page.locator('#ed-paste-payload').getAttribute('data-html')) as string;
    const text = plainTextFromHtml(html);

    await pasteHtml(page, '#ed-paste-preserve', html, text);
    await expect.poll(async () => (await editorState(preserveEditor)).plainText).toContain('PST-BB3D');

    await preserveEditor.click();
    await page.keyboard.press('Control+Z');
    await expect.poll(async () => (await editorState(preserveEditor)).plainText).toBe(initial.plainText);

    await page.keyboard.press('Control+Y');
    await expect.poll(async () => (await editorState(preserveEditor)).plainText).toContain('PST-BB3D');
    const redone = await editorState(preserveEditor);
    expect(`${redone.plainText}\n${await preserveEditor.innerHTML()}`).not.toMatch(/<script|mso-|<o:p|onerror|qapPasteAttack/i);
    expect(redone.boldChars).toBeGreaterThan(0);
  });

  test('clipboard denial feedback and paste-only normalization are machine-readable', async ({ page }) => {
    await gotoScenario(page, CLIPBOARD_PATH);
    const lab = page.locator('#ed-clipboard-lab');
    await expect(page.locator('#ed-copy-token')).toHaveAttribute('data-token', 'CLIP-B035');

    await page.locator('#ed-failure-mode').selectOption('denied-error');
    await page.locator('#ed-copy-button').click();
    await expect(lab).toHaveAttribute('data-copy-outcome', 'error');
    await expect(lab).toHaveAttribute('data-copy-channel', 'none');
    await expect(lab).toHaveAttribute('data-clipboard-feedback', 'error');
    await expect(lab).toHaveAttribute('data-copy-attempts', '1');

    await pasteHtml(page, '#ed-paste-only', '', '  CLIP-TOKEN\nsecond line  ');
    await expect(lab).toHaveAttribute('data-paste-only-value', 'CLIP-TOKEN second line');
    await expect(lab).toHaveAttribute('data-paste-only-count', '1');

    await page.locator('#ed-paste-only').press('x');
    await expect(lab).toHaveAttribute('data-blocked-key-count', '1');
    await expect(lab).toHaveAttribute('data-paste-only-value', 'CLIP-TOKEN second line');
  });
});
