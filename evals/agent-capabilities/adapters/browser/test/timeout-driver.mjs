export async function drive({ page }) {
  await page.getByLabel('Name', { exact: true }).fill('Rina Demo');
  throw new Error('model_call_timeout');
}
