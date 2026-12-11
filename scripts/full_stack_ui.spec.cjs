const {test, expect} = require('@playwright/test');

test('shows the Java-to-Python advisory result and clears it on credential change', async ({page}) => {
  await page.goto('http://127.0.0.1:8080');
  const token = page.getByLabel('Access token');
  await token.fill(process.env.OPS_TOKEN);
  await page.getByRole('button', {name: 'Refresh incidents'}).click();
  const row = page.getByRole('row').filter({hasText: 'synthetic-payments'}).filter({has: page.getByRole('cell', {name: '900', exact: true})});
  await expect(row).toBeVisible();
  await row.getByRole('button', {name: 'Analyze'}).click();
  const result = page.getByRole('region', {name: 'Advisory analysis'});
  await expect(result).toContainText('Unusual deterioration detected from 24 earlier samples.');
  await expect(result).toContainText('not a root-cause diagnosis');
  page.once('dialog', dialog => dialog.accept());
  await row.getByRole('button', {name: 'Simulate recovery'}).click();
  await expect(page.getByRole('status')).toHaveText('Simulation completed. No real infrastructure changed.');
  await token.fill('invalid');
  await expect(result).toHaveCount(0);
  await expect(row).toHaveCount(0);
});

test('injects synthetic telemetry through the Angular dashboard', async ({page}) => {
  await page.goto('http://127.0.0.1:8080');
  await page.getByLabel('Access token').fill(process.env.OPS_TOKEN);
  const service = 'ui-demo-' + Date.now();
  await page.getByLabel('Service', {exact:true}).fill(service);
  await page.getByLabel('Latency (ms)', {exact:true}).fill('850');
  await page.getByLabel('Error rate (0–1)', {exact:true}).fill('0.12');
  await page.getByRole('button', {name:'Submit telemetry'}).click();
  await expect(page.getByRole('status')).toHaveText('Telemetry accepted; incident detected.');
  await expect(page.getByRole('row').filter({hasText:service})).toBeVisible();
});
