import { test, expect } from '@playwright/test';

// Break-glass model: an emergency grant that must (a) work when the
// normal path is down, (b) emit an alert on every use, and
// (c) auto-expire — a grant without expiry is a standing hole.
interface Grant {
  subject: string;
  expiresAt: number;
  alertSent: boolean;
}

const alerts: string[] = [];

function issueBreakGlass(subject: string, now: number): Grant {
  alerts.push(`break-glass used by ${subject}`);
  return { subject, expiresAt: now + 15 * 60_000, alertSent: true };
}

test.describe('break-glass and exception testing', () => {
  test('emergency grant is issued when requested', () => {
    const g = issueBreakGlass('oncall@qapractices.com', Date.now());
    expect(g.expiresAt).toBeGreaterThan(Date.now());
  });

  test('every break-glass use emits an alert', () => {
    alerts.length = 0;
    issueBreakGlass('oncall@qapractices.com', Date.now());
    expect(alerts).toHaveLength(1);
    expect(alerts[0]).toContain('oncall@qapractices.com');
  });

  test('grant auto-expires within the emergency window', () => {
    const now = Date.now();
    const g = issueBreakGlass('oncall@qapractices.com', now);
    expect(g.expiresAt - now).toBeLessThanOrEqual(60 * 60_000);
  });

  test('no break-glass session survives after expiry', () => {
    const now = Date.now();
    const g = issueBreakGlass('oncall@qapractices.com', now);
    const after = now + 16 * 60_000;
    expect(after > g.expiresAt).toBe(true);
  });
});
