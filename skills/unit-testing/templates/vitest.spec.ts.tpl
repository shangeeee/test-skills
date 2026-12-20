import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import fc from 'fast-check';

type Row = { size: string; role: string; mode: string };
const rows: Row[] = JSON.parse(readFileSync(process.env.TEST_MATRIX ?? 'test-matrix.json', 'utf8'));

// Remplacer par l'import de la fonction et par un oracle issu de son contrat.
function acceptsSize(size: number): boolean {
  return size >= 1 && size <= 10;
}

describe('size validation', () => {
  it.each(rows)('validates size for $role / $mode / $size', ({ size }) => {
    // Arrange
    const input = Number(size.replace(/^~/, ''));
    const expected = input >= 1 && input <= 10;
    // Act
    const actual = acceptsSize(input);
    // Assert
    expect(actual).toBe(expected);
  });

  it('accepts every integer in the valid partition', () => {
    // Arrange
    const validSizes = fc.integer({ min: 1, max: 10 });
    // Act / Assert
    fc.assert(fc.property(validSizes, size => expect(acceptsSize(size)).toBe(true)));
  });
});
