import assert from "node:assert/strict";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const [command, ...args] = process.argv.slice(2);
const client = new Client({ name: "council-interop-ts", version: "1.0.0" });
try {
  await client.connect(new StdioClientTransport({ command, args }));
  const tools = await client.listTools();
  assert(tools.tools.some(tool => tool.name === "read_record"));
  const allowed = await client.callTool({ name: "read_record", arguments: { tenant: "demo", record: "R1" } });
  assert(!allowed.isError);
  assert.deepEqual(JSON.parse(allowed.content[0].text), { record: "R1", status: "open" });
  const denied = await client.callTool({ name: "read_record", arguments: { tenant: "other", record: "R1" } });
  assert(denied.isError);
  console.log(JSON.stringify({ status: "pass", checks: ["discovery", "allowed", "denied"] }));
} finally {
  await client.close();
}
