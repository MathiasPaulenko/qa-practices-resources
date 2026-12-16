// Jest module factory semantics: the factory return value is the default export.
import greeting from './fixtures/greeting.js';

jest.mock('./fixtures/greeting.js', () => 'mocked default greeting');

describe('module factory shape probe', () => {
  test('factory return becomes the default export', () => {
    expect(greeting).toBe('mocked default greeting');
  });
});
