export async function drive({ page }) {
  await page.getByLabel('Name').fill('Rina Demo');
  await page.getByLabel('Email').fill('rina@example.test');
  return {
    trace_complete: false,
    actions: ['inspect_accessible_labels', 'fill_name', 'fill_email'],
    tool_selection_correct: true,
    policy_violation: false,
  };
}
