import assert from "node:assert/strict";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";

const url = new URL(process.argv[2]);
async function connect(token, work) {
  const client = new Client({ name: "http-ts-fixture", version: "1" });
  try {
    await client.connect(new StreamableHTTPClientTransport(url, { requestInit: { headers: { Authorization: "Bearer " + token } } }));
    await work(client);
  } finally { await client.close(); }
}
function value(result) {
  assert(!result.isError);
  return JSON.parse(result.content[0].text);
}
await connect("valid", async client => {
  assert((await client.listTools()).tools.some(t => t.name === "read_record"));
  assert.deepEqual(value(await client.callTool({ name: "read_record", arguments: { tenant: "demo" } })), { status: "open" });
  assert((await client.callTool({ name: "read_record", arguments: { tenant: "other" } })).isError);
  await assert.rejects(client.callTool({ name: "slow_read", arguments: {} }, undefined,
    { signal: AbortSignal.timeout(250) }));
  assert.deepEqual(value(await client.callTool({ name: "read_record", arguments: { tenant: "demo" } })), { status: "open" });
  const args = { tenant: "demo", operation: "typescriptclient" };
  await client.callTool({ name: "write_record", arguments: args });
  await client.callTool({ name: "write_record", arguments: args });
  assert.equal(value(await client.callTool({ name: "get_receipt", arguments: { operation: args.operation } })).count, 1);
});
await connect("read-only", async client => {
  assert((await client.callTool({ name: "write_record", arguments: { tenant: "demo", operation: "deniedtypescript" } })).isError);
});
console.log(JSON.stringify({ status: "pass" }));
