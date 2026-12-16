// Intentionally has no imports: Jest injects these globals by default.
describe('globals probe', () => {
  test('runs without importing test APIs', () => {
    expect(true).toBe(true);
  });
});
