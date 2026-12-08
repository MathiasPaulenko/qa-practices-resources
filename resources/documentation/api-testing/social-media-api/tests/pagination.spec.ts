import { test, expect } from '@playwright/test';

async function* allPosts(fetchFn: (url: string) => Promise<any>, firstUrl: string) {
  let url: string | undefined = firstUrl;
  while (url) {
    const res = await fetchFn(url);
    const data = await res.json();
    for (const post of data.data ?? []) yield post;
    url = data.paging?.next; // undefined when exhausted
  }
}

const PAGES: Record<string, any> = {
  'u1': { data: [{ id: 'p1' }, { id: 'p2' }], paging: { next: 'u2' } },
  'u2': { data: [{ id: 'p3' }], paging: { next: 'u3' } },
  'u3': { data: [] }, // exhausted — no paging block
};

test('walks paging.next until exhausted', async () => {
  const fetchFn = async (url: string) => ({ json: async () => PAGES[url] });
  const ids: string[] = [];
  for await (const post of allPosts(fetchFn, 'u1')) ids.push(post.id);
  expect(ids).toEqual(['p1', 'p2', 'p3']);
});

test('handles empty first page', async () => {
  const fetchFn = async () => ({ json: async () => ({ data: [] }) });
  const ids: string[] = [];
  for await (const post of allPosts(fetchFn, 'u1')) ids.push(post.id);
  expect(ids).toEqual([]);
});
