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
      test.skip(
        browser.browserType().name() !== row.browser,
        `matrix row targets ${row.browser}`,
      );
      const [width, height] = row.viewport.split('x').map(Number);
      const context = await browser.newContext({
        viewport: { width, height },
      });
      const page = await context.newPage();

      try {
        await page.goto(process.env.BASE_URL ?? 'http://127.0.0.1:3000');
        await page.getByLabel('Role').selectOption(row.role);
        await page.getByLabel('State').selectOption(row.state);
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
