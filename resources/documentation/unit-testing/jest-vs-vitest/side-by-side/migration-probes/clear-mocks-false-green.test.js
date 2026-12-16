// A negative assertion can turn green when setup history is cleared before the test body.
const runnerApi = typeof jest !== 'undefined' ? jest : vi;
const setupCallMock = runnerApi.fn();

describe('clearMocks false-green probe', () => {
  beforeAll(() => {
    setupCallMock('called during setup');
  });

  test('negative assertion still sees the setup call', () => {
    expect(setupCallMock).not.toHaveBeenCalled();
  });
});
