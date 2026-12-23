// math.test.mocha.js
import { expect } from 'chai';
import sinon from 'sinon';
import { sum } from './math.js';

describe('math utilities', () => {
  it('sums two numbers', () => {
    expect(sum(2, 3)).to.equal(5);
  });

  it('handles mocking with sinon', () => {
    const stub = sinon.stub().returns(42);
    expect(stub()).to.equal(42);
  });
});
