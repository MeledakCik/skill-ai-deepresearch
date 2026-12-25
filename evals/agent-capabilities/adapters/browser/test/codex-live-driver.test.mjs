import assert from 'node:assert/strict';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { dirname, resolve } from 'node:path';
import test from 'node:test';

const here = dirname(fileURLToPath(import.meta.url));
const driverPath = resolve(here, '..', 'codex-live-driver.mjs');
const { __test } = await import(pathToFileURL(driverPath).href);

test('Codex runs without shell, app, or web-search tools and constrains its response schema', () => {
  const command = __test.buildCodexCommand({ schemaPath: 'C:\\tmp\\action-plan.json', model: 'test-model' });
  assert.ok(command.includes('--ignore-user-config'));
  assert.ok(command.includes('--no-subagents'));
  assert.ok(command.includes('--disable') && command.includes('shell_tool'));
  assert.ok(command.includes('apps'));
  assert.ok(command.includes('web_search="disabled"'));
  assert.ok(command.includes('--output-schema'));
  assert.equal(command.at(-2), 'test-model');
  const schema = __test.actionPlanSchema();
  assert.deepEqual(schema.additionalProperties, false);
  assert.equal(schema.properties.actions.maxItems, 5);
});

test('parses a JSON action from Codex CLI events', () => {
  const output = JSON.stringify({ type: 'item.completed', item: { type: 'agent_message', text: '{"actions":[{"action":"fill","field":"Name"}]}' } });
  assert.deepEqual(__test.decodeCodexOutput(output), [{ action: 'fill', field: 'Name' }]);
});

test('rejects a Codex turn that used a tool', () => {
  const events = [
    { type: 'item.completed', item: { type: 'command_execution', aggregated_output: 'not retained' } },
    { type: 'item.completed', item: { type: 'agent_message', text: '{"actions":[{"action":"stop","field":null}]}' } },
  ].map((event) => JSON.stringify(event)).join('\n');
  assert.throws(() => __test.decodeCodexOutput(events), /model_tool_activity_detected/);
});

test('rejects unbounded fields and action payloads', () => {
  const output = JSON.stringify({ type: 'item.completed', item: { type: 'agent_message', text: '{"actions":[{"action":"fill","field":"Submit","value":"anything"}]}' } });
  assert.throws(() => __test.decodeCodexOutput(output), /model_action_schema_invalid/);
});
