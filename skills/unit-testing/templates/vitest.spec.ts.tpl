import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import fc from 'fast-check';

type MatrixRow = Record<string, string | number | boolean | null> & {
  _isInvalid: boolean;
};
const rows: MatrixRow[] = JSON.parse(
  readFileSync(process.env.TEST_MATRIX ?? 'test-matrix.json', 'utf8'),
);

function hydrate(row: MatrixRow): DomainInput {
  // Convert generator scalars to the exact types required by the domain contract.
  throw new Error('Implement domain hydration');
}

describe('feature contract', () => {
  it.each(rows)('validates generated row %#', row => {
    // Arrange
    const input = hydrate(row);
    const expected = !row._isInvalid;
    // Act: use a contract-derived oracle independent of the production function.
    const actual = validate(input);
    // Assert
    expect(actual).toBe(expected);
  });

  it('preserves the valid-domain invariant', () => {
    fc.assert(
      fc.property(fc.integer({ min: 1, max: 10 }), value => {
        expect(validate(value)).toBe(true);
      }),
    );
  });
});
