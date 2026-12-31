import { expect } from 'chai';
import { describe, it } from 'mocha';
import { multiplyPositive } from '../typed-math.js';

describe('mocha typescript probe', () => {
  it('transpiles and runs TypeScript source', () => {
    expect(multiplyPositive(3, 4)).to.equal(12);
  });
});
