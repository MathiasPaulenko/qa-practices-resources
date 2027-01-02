import { expect } from 'chai';
import { describe, it } from 'mocha';
import { sum } from './sloppy-math.js';

describe('sloppy-math', () => {
  it('sum adds at runtime even though the module has a type error', () => {
    expect(sum(2, 3)).to.equal(5);
  });
});
