// Written with Vitest semantics: the mock state object keeps its identity across mockClear.
const runnerApi = typeof jest !== 'undefined' ? jest : vi;

describe('mock state persistence probe', () => {
  test('mock.mock keeps the same object reference after mockClear', () => {
    const mock = runnerApi.fn();
    const state = mock.mock;

    mock('value');
    mock.mockClear();

    expect(state).toBe(mock.mock);
  });
});
