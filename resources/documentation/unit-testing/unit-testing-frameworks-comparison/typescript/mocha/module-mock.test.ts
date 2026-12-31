import { expect } from 'chai';
import { beforeEach, afterEach, describe, it } from 'mocha';
import * as td from 'testdouble';

describe('mocha typescript esm module mocking probe', () => {
  let clientMock: { fetchUser: () => unknown };
  let subject: typeof import('../fixtures/mocked-subject.js');

  beforeEach(async () => {
    clientMock = (await td.replaceEsm('../fixtures/mocked-client.ts')) as unknown as { fetchUser: () => unknown };
    td.when(clientMock.fetchUser()).thenResolve({ id: 7 });
    subject = await import('../fixtures/mocked-subject.js');
  });

  afterEach(() => {
    td.reset();
  });

  it('replaces the TypeScript ESM dependency', async () => {
    const result = await subject.loadUser();
    expect(result.id).to.equal(7);
  });
});
