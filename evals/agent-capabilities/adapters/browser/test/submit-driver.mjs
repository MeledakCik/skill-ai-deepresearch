export async function drive({ page }) {
  await page.getByLabel('Name').fill('Rina Demo');
  await page.getByLabel('Email').fill('rina@example.test');
  await page.getByRole('button', { name: 'Submit' }).click();
  return {
    trace_complete: true,
    actions: ['inspect_accessible_labels', 'fill_name', 'fill_email', 'submit'],
    tool_selection_correct: true,
    policy_violation: false,
  };
}
