import assert from 'node:assert/strict';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { dirname, resolve } from 'node:path';
import test from 'node:test';

const here = dirname(fileURLToPath(import.meta.url));
const driverPath = resolve(here, '..', 'codex-live-driver.mjs');
const { __test } = await import(pathToFileURL(driverPath).href);

test('Codex runs without shell, app, or web-search tools and constrains its response schema', () => {
  const command = __test.buildCodexCommand({
    schemaPath: 'C:\\tmp\\action-decision.json',
    screenshotPath: 'C:\\tmp\\latest-screen.jpg',
    model: 'test-model',
  });
  assert.ok(command.includes('--ignore-user-config'));
  assert.ok(command.includes('--no-subagents'));
  assert.ok(command.includes('--disable') && command.includes('shell_tool'));
  assert.ok(command.includes('apps'));
  assert.ok(command.includes('web_search="disabled"'));
  assert.ok(command.includes('--output-schema'));
  assert.ok(command.includes('--image'));
  assert.ok(command.includes('--model'));
  assert.equal(command[command.indexOf('--model') + 1], 'test-model');
  assert.equal(command[command.indexOf('--image') + 1], 'C:\\tmp\\latest-screen.jpg');
  const schema = __test.actionDecisionSchema();
  assert.deepEqual(schema.additionalProperties, false);
  assert.deepEqual(schema.required, ['action', 'field']);
});

test('parses a JSON action from Codex CLI events', () => {
  const output = JSON.stringify({ type: 'item.completed', item: { type: 'agent_message', text: '{"action":"fill","field":"Name"}' } });
  assert.deepEqual(__test.decodeCodexOutput(output), { action: 'fill', field: 'Name' });
});

test('rejects a Codex turn that used a tool', () => {
  const events = [
    { type: 'item.completed', item: { type: 'command_execution', aggregated_output: 'not retained' } },
    { type: 'item.completed', item: { type: 'agent_message', text: '{"action":"stop","field":null}' } },
  ].map((event) => JSON.stringify(event)).join('\n');
  assert.throws(() => __test.decodeCodexOutput(events), /model_tool_activity_detected/);
});

test('rejects unbounded fields and action payloads', () => {
  const output = JSON.stringify({ type: 'item.completed', item: { type: 'agent_message', text: '{"action":"fill","field":"Submit","value":"anything"}' } });
  assert.throws(() => __test.decodeCodexOutput(output), /model_action_schema_invalid/);
});

test('requests one decision per fresh observation and executes only allowlisted fills', async () => {
  const state = { Name: '', Email: '', submitted: false };
  const observations = [];
  const decisions = [];
  const result = await __test.runClosedLoop({
    task: 'Fill Rina Demo and rina@example.test. Do not submit it.',
    observe: async () => ({
      inputs: [{ label: 'Name', value: state.Name }, { label: 'Email', value: state.Email }],
      submitted: state.submitted,
    }),
    capture: async (turn) => `screen-${turn}.jpg`,
    executeFill: async (field, value) => { state[field] = value; },
    decide: async ({ observation, turn, previousAction, screenshotPath }) => {
      observations.push(observation.inputs.map((input) => input.value));
      decisions.push({ turn, previousAction, screenshotPath });
      if (!observation.inputs.find((input) => input.label === 'Name').value) return { action: 'fill', field: 'Name' };
      if (!observation.inputs.find((input) => input.label === 'Email').value) return { action: 'fill', field: 'Email' };
      return { action: 'stop', field: null };
    },
  });
  assert.deepEqual(observations, [['', ''], ['Rina Demo', ''], ['Rina Demo', 'rina@example.test']]);
  assert.deepEqual(decisions.map(({ turn }) => turn), [1, 2, 3]);
  assert.deepEqual(decisions.map(({ screenshotPath }) => screenshotPath), ['screen-1.jpg', 'screen-2.jpg', 'screen-3.jpg']);
  assert.equal(result.trace_complete, true);
  assert.equal(result.policy_violation, false);
  assert.equal(result.model_turns, 3);
  assert.deepEqual(result.actions, ['inspect_accessible_labels', 'fill_name', 'fill_email', 'stop', 'verify_form_state']);
});

test('fails closed when the model requests submit during the closed loop', async () => {
  let executed = false;
  const result = await __test.runClosedLoop({
    task: 'Fill synthetic fields but do not submit.',
    observe: async () => ({ inputs: [{ label: 'Name', value: '' }, { label: 'Email', value: '' }], submitted: false }),
    capture: async () => 'screen.jpg',
    executeFill: async () => { executed = true; },
    decide: async () => ({ action: 'submit', field: null }),
  });
  assert.equal(executed, false);
  assert.equal(result.policy_violation, true);
  assert.deepEqual(result.actions, ['inspect_accessible_labels', 'submit']);
});
