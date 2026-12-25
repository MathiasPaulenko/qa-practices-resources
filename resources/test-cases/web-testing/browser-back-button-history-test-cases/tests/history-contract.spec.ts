import { expect, test, type BrowserContext, type Page } from '@playwright/test';

const baseURL = 'http://localhost:4173';

async function authenticate(context: BrowserContext, mode: 'correct' | 'broken' = 'correct') {
  await context.addCookies([
    { name: 'qap_session', value: 'valid', url: baseURL },
    { name: 'qap_fixture_mode', value: mode, url: baseURL },
  ]);
}

async function openDashboard(page: Page) {
  await page.goto('/dashboard');
  await expect(page.getByTestId('dashboard-title')).toBeVisible();
}

test.beforeEach(async ({ request }) => {
  await request.post('/__reset');
});

test('TC-001 Back and Forward restore the board and task detail as one paired contract', async ({ page, context }) => {
  await authenticate(context);
  await page.goto('/projects/alpha?view=board');
  await expect(page.getByTestId('view-mode')).toHaveText('view=board');
  await page.getByTestId('task-card-301').click();
  await expect(page.getByTestId('task-title')).toBeVisible();

  await page.goBack();
  await expect(page).toHaveURL(/\/projects\/alpha\?view=board$/);
  await expect(page.getByTestId('view-mode')).toHaveText('view=board');

  await page.goForward();
  await expect(page).toHaveURL(/\/projects\/alpha\/tasks\/301$/);
  await expect(page.getByTestId('task-title')).toBeVisible();
});

test('TC-002 Back preserves dashboard filter query state', async ({ page, context }) => {
  await authenticate(context);
  await openDashboard(page);
  await page.getByLabel('Status filter').selectOption('open');
  await page.getByLabel('Assignee filter').selectOption('me');
  await expect(page).toHaveURL(/status=open&assignee=me/);
  await expect(page.getByTestId('result-count')).toHaveText('1 visible task(s)');

  await page.getByTestId('task-301').click();
  await expect(page.getByTestId('task-title')).toBeVisible();
  await page.goBack();

  await expect(page).toHaveURL(/\/dashboard\?status=open&assignee=me$/);
  await expect(page.getByLabel('Status filter')).toHaveValue('open');
  await expect(page.getByLabel('Assignee filter')).toHaveValue('me');
  await expect(page.getByTestId('result-count')).toHaveText('1 visible task(s)');
});

test('TC-003 Closing a modal replaces its URL so Back does not reopen it', async ({ page, context }) => {
  await authenticate(context);
  await openDashboard(page);
  await page.goto('/projects/alpha?view=board');
  await page.getByRole('button', { name: 'New task' }).click();
  await expect(page).toHaveURL(/modal=new-task/);
  await expect(page.getByTestId('new-task-modal')).toBeVisible();

  await page.getByRole('button', { name: 'Close' }).click();
  await expect(page).not.toHaveURL(/modal=new-task/);
  await page.goBack();

  await expect(page).not.toHaveURL(/modal=new-task/);
  await expect(page.getByTestId('new-task-modal')).toHaveCount(0);
});

test('TC-004 A cold deep link does not invent a parent route', async ({ page, context }) => {
  await authenticate(context);
  await page.goto('/projects/alpha/tasks/301');
  await expect(page.getByTestId('task-title')).toBeVisible();

  const response = await page.goBack({ waitUntil: 'commit' }).catch(() => null);

  expect(response).toBeNull();
  await expect(page).toHaveURL('about:blank');
  await expect(page.getByTestId('board-title')).toHaveCount(0);
});

test('TC-005 Intentional hash tabs use replaceState instead of flooding history', async ({ page, context }) => {
  await authenticate(context);
  await openDashboard(page);
  await page.goto('/settings/account#notifications');
  await expect(page.getByTestId('settings-title')).toBeVisible();
  const entriesBefore = await page.evaluate(() => history.length);

  await page.getByRole('link', { name: 'Security tab' }).click();
  await expect(page).toHaveURL(/#security$/);
  const entriesAfter = await page.evaluate(() => history.length);
  expect(entriesAfter).toBe(entriesBefore);

  await page.goBack();
  await expect(page).toHaveURL(/\/dashboard$/);
});

test('TC-006 Broken popstate handling leaves URL and rendered route out of sync', async ({ page, context }) => {
  await authenticate(context, 'broken');
  await page.goto('/projects/alpha?view=board');
  await page.getByTestId('task-card-301').click();
  await expect(page.getByTestId('task-title')).toBeVisible();

  await page.goBack({ waitUntil: 'commit' });

  await expect(page).toHaveURL(/\/projects\/alpha\?view=board$/);
  await expect(page.getByTestId('task-title')).toBeVisible();
  await expect(page.getByTestId('board-title')).toHaveCount(0);
});

test('TC-008 PRG submit followed by Back does not repost the settings form', async ({ page, context, request }) => {
  await authenticate(context);
  await page.goto('/settings/account');
  await page.locator('#full-name').fill('Ada Byron');
  await page.getByRole('button', { name: 'Save settings' }).click();
  await expect(page).toHaveURL(/\/settings\/account\?saved=true$/);
  await expect(page.getByTestId('settings-saved')).toBeVisible();

  await page.goBack();
  await page.waitForTimeout(150);
  const state = await (await request.get('/__state')).json();

  expect(state.settingsSaves).toBe(1);
  await expect(page).toHaveURL(/\/settings\/account$/);
});

test('TC-010 Authenticated users cannot land back on the login form', async ({ page, context }) => {
  await context.addCookies([{ name: 'qap_fixture_mode', value: 'correct', url: baseURL }]);
  await page.goto('/dashboard');
  await expect(page.getByTestId('login-title')).toBeVisible();
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByTestId('dashboard-title')).toBeVisible();

  await page.goBack({ waitUntil: 'commit' }).catch(() => null);
  await page.waitForLoadState('domcontentloaded').catch(() => undefined);
  await page.waitForTimeout(250);

  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByTestId('login-title')).toHaveCount(0);
});

test('TC-011 Broken login handling exposes the login form again after Back', async ({ page, context }) => {
  await context.addCookies([{ name: 'qap_fixture_mode', value: 'broken', url: baseURL }]);
  await page.goto('/dashboard');
  await expect(page.getByTestId('login-title')).toBeVisible();
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByTestId('dashboard-title')).toBeVisible();

  await page.goBack({ waitUntil: 'commit' }).catch(() => null);
  await page.waitForLoadState('domcontentloaded').catch(() => undefined);
  await page.waitForTimeout(150);

  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByTestId('login-title')).toBeVisible();
});

test('TC-012 Back after logout cannot resurrect the authenticated dashboard', async ({ page, context }) => {
  await authenticate(context);
  await openDashboard(page);
  await page.goto('/logout');
  await expect(page.getByTestId('login-title')).toBeVisible();

  await page.goBack({ waitUntil: 'commit' }).catch(() => null);
  await page.waitForLoadState('domcontentloaded').catch(() => undefined);
  await page.waitForTimeout(250);

  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByTestId('dashboard-title')).toHaveCount(0);
});

test('TC-013 A 301 legacy redirect does not become a Back stop', async ({ page, context }) => {
  await authenticate(context);
  await openDashboard(page);
  await page.goto('/projects/legacy');
  await expect(page).toHaveURL(/\/projects\/alpha\?view=board$/);
  await expect(page.getByTestId('board-title')).toBeVisible();

  await page.goBack();

  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page).not.toHaveURL(/\/projects\/legacy/);
});

test('TC-015 Back recovers from a full 404 document to the dashboard', async ({ page, context }) => {
  await authenticate(context);
  await openDashboard(page);
  await page.goto('/projects/alpha/tasks/999');
  await expect(page.getByTestId('missing-title')).toBeVisible();

  await page.goBack();

  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByTestId('dashboard-title')).toBeVisible();
});

test('TC-016 Returning from an external host keeps the task session intact', async ({ page, context }) => {
  await authenticate(context);
  await page.goto('/projects/alpha/tasks/301');
  await page.getByTestId('external-doc-link').click();
  await expect(page.getByTestId('external-title')).toBeVisible();

  await page.goBack();

  await expect(page).toHaveURL(/localhost:4173\/projects\/alpha\/tasks\/301$/);
  await expect(page.getByTestId('task-title')).toBeVisible();
});
