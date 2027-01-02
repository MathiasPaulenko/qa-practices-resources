export function sum(a: number, b: number): number {
  return a + b;
}

// Type error the runtime never notices: nothing reads this binding,
// so transpile-only execution passes while tsc rejects it with TS2322.
export const sloppyTotal: number = 'not a number';
