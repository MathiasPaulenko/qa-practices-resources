export const PLAYGROUND_BASE = 'https://qapractices.com';
export const EXPECTED_REFERENCE = 'REG-7568A6E1';

export const REGISTRATION_INPUT = {
  firstName: 'Ada',
  lastName: 'Lovelace',
  email: 'ada@example.test',
  password: 'correct horse',
  confirmPassword: 'correct horse',
  birthDate: '1990-12-10',
  birthDateKeys: '12101990',
  country: 'us',
  state: 'ca',
  city: 'san-francisco',
  gender: 'other',
  interest: 'automation',
};

export function registrationUrl({ seed = 42, latency = 0, errorRate = 0, problem = null } = {}) {
  const params = new URLSearchParams({ seed: String(seed), latency: String(latency), errorRate: String(errorRate) });
  if (problem) params.set('problem', problem);
  return `${PLAYGROUND_BASE}/playground/practice-form/registration/?${params.toString()}`;
}

export async function prepareRegistrationPage(page, options = {}) {
  await page.goto(registrationUrl(options), { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#playground-scenario-host[data-client-ready="true"] #pf-registration-form', { timeout: 20_000 });
  if ((await page.locator('#cookie-accept').count()) > 0) {
    await page.locator('#cookie-accept').click();
  }
  const hook = page.locator('#pf-seed-hook');
  return {
    ...REGISTRATION_INPUT,
    username: await hook.getAttribute('data-available-username'),
    reference: await hook.getAttribute('data-reference'),
  };
}

export async function fillAutomated(page, input) {
  await page.fill('#pf-firstName', input.firstName);
  await page.fill('#pf-lastName', input.lastName);
  await page.fill('#pf-username', input.username);
  await page.fill('#pf-email', input.email);
  await page.fill('#pf-password', input.password);
  await page.fill('#pf-confirmPassword', input.confirmPassword);
  await page.fill('#pf-birthDate', input.birthDate);
  await page.selectOption('#pf-country', input.country);
  await page.waitForFunction(() => Number(document.querySelector('#pf-state')?.getAttribute('data-state-options-count')) > 0);
  await page.selectOption('#pf-state', input.state);
  await page.waitForFunction(() => Number(document.querySelector('#pf-city')?.getAttribute('data-city-options-count')) > 0);
  await page.selectOption('#pf-city', input.city);
  await page.check(`#pf-gender-${input.gender}`);
  await page.check(`#pf-interest-${input.interest}`);
  await page.check('#pf-terms');
  await page.waitForSelector('#pf-username[data-username-state="available"]');
}

async function typeLikePacedTester(page, selector, value, delay) {
  await page.click(selector);
  await page.waitForTimeout(180);
  await page.locator(selector).pressSequentially(value, { delay });
}

async function selectLikePacedTester(page, selector, value) {
  await page.click(selector);
  await page.waitForTimeout(650);
  await page.selectOption(selector, value);
  await page.waitForTimeout(350);
}

export async function fillManualPaced(page, input, { keyDelay = 120 } = {}) {
  await typeLikePacedTester(page, '#pf-firstName', input.firstName, keyDelay);
  await typeLikePacedTester(page, '#pf-lastName', input.lastName, keyDelay);
  await typeLikePacedTester(page, '#pf-username', input.username, keyDelay);
  await typeLikePacedTester(page, '#pf-email', input.email, keyDelay);
  await typeLikePacedTester(page, '#pf-password', input.password, keyDelay);
  await typeLikePacedTester(page, '#pf-confirmPassword', input.confirmPassword, keyDelay);
  await typeLikePacedTester(page, '#pf-birthDate', input.birthDateKeys, keyDelay);
  await selectLikePacedTester(page, '#pf-country', input.country);
  await page.waitForFunction(() => Number(document.querySelector('#pf-state')?.getAttribute('data-state-options-count')) > 0);
  await selectLikePacedTester(page, '#pf-state', input.state);
  await page.waitForFunction(() => Number(document.querySelector('#pf-city')?.getAttribute('data-city-options-count')) > 0);
  await selectLikePacedTester(page, '#pf-city', input.city);
  await page.click(`#pf-gender-${input.gender}`);
  await page.waitForTimeout(240);
  await page.click(`#pf-interest-${input.interest}`);
  await page.waitForTimeout(240);
  await page.click('#pf-terms');
  await page.waitForSelector('#pf-username[data-username-state="available"]');
}

export async function submitOnce(page) {
  const form = page.locator('#pf-registration-form');
  const previous = Number((await form.getAttribute('data-submit-attempts')) || '0');
  await page.click('#pf-submit');
  await page.waitForFunction((prev) => {
    const el = document.querySelector('#pf-registration-form');
    return el && Number(el.getAttribute('data-submit-attempts') || '0') > prev && ['success', 'error'].includes(el.getAttribute('data-form-state') || '');
  }, previous, { timeout: 10_000 });
  return readSubmissionState(page);
}

export async function submitWithRetryOnServerError(page, maxAttempts = 3) {
  const results = [];
  for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
    const result = await submitOnce(page);
    results.push(result);
    if (result.response !== 'server-error') break;
  }
  return results;
}

export async function readSubmissionState(page) {
  const form = page.locator('#pf-registration-form');
  return {
    formState: await form.getAttribute('data-form-state'),
    response: await form.getAttribute('data-submit-response'),
    attempts: Number((await form.getAttribute('data-submit-attempts')) || '0'),
    validationErrors: Number((await form.getAttribute('data-error-count')) || '0'),
    reference: (await page.locator('#pf-success-reference').count()) > 0 ? await page.locator('#pf-success-reference').textContent() : null,
  };
}

export function summarizeDurations(runs) {
  const durations = runs.map((run) => run.durationMs).sort((a, b) => a - b);
  const middle = Math.floor(durations.length / 2);
  const median = durations.length % 2 === 0 ? (durations[middle - 1] + durations[middle]) / 2 : durations[middle];
  return {
    count: durations.length,
    medianMs: Math.round(median),
    minMs: durations[0],
    maxMs: durations[durations.length - 1],
  };
}
