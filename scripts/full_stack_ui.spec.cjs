const {test, expect} = require('@playwright/test');

test('shows the Java-to-Python advisory result and clears it on credential change', async ({page}) => {
  await page.goto('http://127.0.0.1:8080');
  const token = page.getByLabel('Operator token');
  await token.fill(process.env.OPS_TOKEN);
  await page.getByRole('button', {name: 'Refresh incidents'}).click();
  const row = page.getByRole('row').filter({hasText: 'synthetic-payments'});
  await expect(row).toBeVisible();
  await row.getByRole('button', {name: 'Analyze'}).click();
  const result = page.getByRole('region', {name: 'Advisory analysis'});
  await expect(result).toContainText('Unusual deterioration detected from 24 earlier samples.');
  await expect(result).toContainText('not a root-cause diagnosis');
  await token.fill('invalid');
  await expect(result).toHaveCount(0);
  await expect(row).toHaveCount(0);
});
