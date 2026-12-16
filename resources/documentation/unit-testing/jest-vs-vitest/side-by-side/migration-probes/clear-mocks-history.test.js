// Written with Jest semantics: mock call history persists across tests unless clearMocks is enabled.
const runnerApi = typeof jest !== 'undefined' ? jest : vi;
const sharedHistoryMock = runnerApi.fn();

describe('clearMocks history probe', () => {
  test('first test records one call', () => {
    sharedHistoryMock();
    expect(sharedHistoryMock).toHaveBeenCalledTimes(1);
  });

  test('second test still sees the first call', () => {
    sharedHistoryMock();
    expect(sharedHistoryMock).toHaveBeenCalledTimes(2);
  });
});
