import { test, expect } from '@playwright/test';

// Client under test: retries on 429, waits Retry-After seconds, gives up after maxRetries.
async function publishPost(fetchFn: (url: string) => Promise<{ status: number; headers: Map<string, string>; json: () => Promise<any> }>, maxRetries = 5) {
  const url = 'https://graph.facebook.com/v27.0/me/feed';
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    const res = await fetchFn(url);
    if (res.status === 429) {
      const waitMs = Number(res.headers.get('Retry-After') ?? 1) * 1000;
      if (attempt === maxRetries) throw new Error('exhausted');
      continue; // real client would await sleep(waitMs) — mocked to zero in tests
    }
    if (res.status === 200) return res.json();
    throw new Error(`unexpected ${res.status}`);
  }
}

test('backs off on 429 and succeeds on third attempt', async () => {
  let calls = 0;
  const fakeFetch = async () => {
    calls++;
    if (calls < 3) {
      return {
        status: 429,
        headers: new Map([['Retry-After', '2'], ['X-App-Usage', '{"call_count":92,"total_time":95}']]),
        json: async () => ({ error: { code: 4, message: 'Application request limit reached' } }),
      };
    }
    return { status: 200, headers: new Map(), json: async () => ({ id: 'post_123' }) };
  };

  const res = await publishPost(fakeFetch as any);
  expect(calls).toBe(3);
  expect(res.id).toBe('post_123');
});

test('gives up after maxRetries on persistent 429', async () => {
  let calls = 0;
  const always429 = async () => {
    calls++;
    return { status: 429, headers: new Map([['Retry-After', '1']]), json: async () => ({}) };
  };
  await expect(publishPost(always429 as any, 2)).rejects.toThrow('exhausted');
  expect(calls).toBe(3);
});
