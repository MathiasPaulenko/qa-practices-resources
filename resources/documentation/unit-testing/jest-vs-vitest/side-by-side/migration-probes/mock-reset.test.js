// Written with Jest semantics: mockReset should discard the implementation.
const runnerApi = typeof jest !== 'undefined' ? jest : vi;

describe('mockReset probe', () => {
  test('reset mock returns undefined', () => {
    const mock = runnerApi.fn(() => 'original');

    mock();
    mock.mockReset();

    expect(mock()).toBeUndefined();
  });
});
