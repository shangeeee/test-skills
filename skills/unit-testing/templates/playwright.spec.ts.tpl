import { readFileSync } from 'node:fs';
import { test, expect } from '@playwright/test';

type MatrixRow = {
  browser: string;
  viewport: string;
  role: string;
  state: string;
  _isInvalid: boolean;
};

const rows: MatrixRow[] = JSON.parse(
  readFileSync(process.env.TEST_MATRIX ?? 'test-matrix.json', 'utf8'),
);

test.describe('feature flow', () => {
  for (const [index, row] of rows.entries()) {
    test(`matrix row ${index + 1}: ${JSON.stringify(row)}`, async ({ browser }) => {
      const [width, height] = row.viewport.split('x').map(Number);
      const context = await browser.newContext({
        viewport: { width, height },
        // Configure the project/device to match row.browser where required.
      });
      const page = await context.newPage();

      try {
        await page.goto(process.env.BASE_URL ?? 'http://127.0.0.1:3000');
        // Hydrate role/state into the application's supported controls.
        // Use role-based locators and assert the contract's expected outcome.
        await page.getByRole('button', { name: /continue/i }).click();
        if (row._isInvalid) {
          await expect(page.getByRole('alert')).toBeVisible();
        } else {
          await expect(page.getByRole('main')).toBeVisible();
        }
      } finally {
        await context.close();
      }
    });
  }
});
