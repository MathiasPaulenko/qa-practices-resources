export function multiplyPositive(a: number, b: number): number {
  if (a < 0 || b < 0) {
    throw new Error('positive operands only');
  }
  return a * b;
}
