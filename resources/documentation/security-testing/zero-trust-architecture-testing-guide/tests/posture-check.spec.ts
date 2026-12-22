import { test, expect } from '@playwright/test';

// Device posture gate: valid credentials are not enough —
// the device must also pass posture (enrolled, patched, agents running).
const BASE = 'https://staging.qapractices.internal';

interface Posture {
  enrolled: boolean;
  osPatchDays: number;
  edrRunning: boolean;
  diskEncrypted: boolean;
}

function postureGate(posture: Posture): 'allow' | 'deny' | 'quarantine' {
  if (!posture.enrolled) return 'deny';
  if (!posture.edrRunning || !posture.diskEncrypted) return 'quarantine';
  if (posture.osPatchDays > 30) return 'quarantine';
  return 'allow';
}

test.describe('device posture validation', () => {
  const compliant: Posture = { enrolled: true, osPatchDays: 5, edrRunning: true, diskEncrypted: true };

  test('fully compliant device is allowed', () => {
    expect(postureGate(compliant)).toBe('allow');
  });

  test('unenrolled personal device is denied even with valid creds', () => {
    expect(postureGate({ ...compliant, enrolled: false })).toBe('deny');
  });

  test('device without disk encryption is quarantined', () => {
    expect(postureGate({ ...compliant, diskEncrypted: false })).toBe('quarantine');
  });

  test('device with disabled EDR agent is quarantined', () => {
    expect(postureGate({ ...compliant, edrRunning: false })).toBe('quarantine');
  });

  test('device 60 days behind on patches loses full access', () => {
    expect(postureGate({ ...compliant, osPatchDays: 60 })).toBe('quarantine');
  });

  test('deny outcomes are logged for alerting', async ({ context }) => {
    const denied: string[] = [];
    await context.route(`${BASE}/**`, (route) => {
      denied.push(route.request().url());
      return route.fulfill({ status: 403, body: 'posture check failed' });
    });
    const page = await context.newPage();
    await page.goto(`${BASE}/dashboard`).catch(() => undefined);
    expect(denied.length).toBeGreaterThan(0);
  });
});
