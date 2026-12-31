// math.test.mocha.js
import { expect } from 'chai';
import * as td from 'testdouble';

describe('math utilities', () => {
  let apiMock;
  let math;

  beforeEach(async () => {
    apiMock = await td.replaceEsm('./api.js');
    td.when(apiMock.fetchData()).thenResolve({ id: 1 });
    math = await import('./math.js');
  });

  afterEach(() => {
    td.reset();
  });

  it('sums two numbers', () => {
    expect(math.sum(2, 3)).to.equal(5);
  });

  it('mocks async fetch', async () => {
    const data = await math.asyncFetch();
    expect(data.id).to.equal(1);
  });
});
