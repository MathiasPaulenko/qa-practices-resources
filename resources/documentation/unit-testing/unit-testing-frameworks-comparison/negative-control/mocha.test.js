import { expect } from 'chai';
import { describe, it } from 'mocha';

describe('negative control', () => {
  it('must fail when the runner is discriminating', () => {
    expect(2 + 2).to.equal(5);
  });
});
