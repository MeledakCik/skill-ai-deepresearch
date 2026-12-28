import { setTimeout as delay } from "node:timers/promises";
import { createServer } from "node:http";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { ListToolsRequestSchema, CallToolRequestSchema } from "@modelcontextprotocol/sdk/types.js";

const port = Number(process.argv[2]);
const receipts = new Map();
const text = value => ({ content: [{ type: "text", text: JSON.stringify(value) }] });
const denied = () => ({ isError: true, content: [{ type: "text", text: "denied" }] });
const schema = properties => ({ type: "object", properties: Object.fromEntries(properties.map(k => [k, { type: "string" }])), required: properties });
const http = createServer(async (req, res) => {
  if (req.url !== "/mcp") { res.writeHead(404).end(); return; }
  const token = req.headers.authorization?.replace(/^Bearer /, "");
  if (!["valid", "read-only", "no-scope"].includes(token)) { res.writeHead(401).end(); return; }
  if (token === "no-scope") { res.writeHead(403).end(); return; }
  const server = new Server({ name: "http-typescript-fixture", version: "1" }, { capabilities: { tools: {} } });
  server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools: [
    { name: "read_record", inputSchema: schema(["tenant"]) },
    { name: "write_record", inputSchema: schema(["tenant", "operation"]) },
    { name: "get_receipt", inputSchema: schema(["operation"]) },
    { name: "slow_read", inputSchema: schema([]) }
  ] }));
  server.setRequestHandler(CallToolRequestSchema, async (request, extra) => {
    const a = request.params.arguments ?? {};
    if (request.params.name === "slow_read") {
      try { await delay(10000, undefined, { signal: extra.signal }); } catch { return denied(); }
      return text({ status: "open" });
    }
    if (request.params.name === "read_record" && a.tenant === "demo") return text({ status: "open" });
    if (request.params.name === "write_record") {
      if (token !== "valid" || a.tenant !== "demo" || typeof a.operation !== "string" || !/^[a-zA-Z0-9]{1,50}$/.test(a.operation)) return denied();
      if (!receipts.has(a.operation)) receipts.set(a.operation, { operation: a.operation, count: 1 });
      return text(receipts.get(a.operation));
    }
    if (request.params.name === "get_receipt") return text(receipts.get(a.operation) ?? { count: 0 });
    return denied();
  });
  const transport = new StreamableHTTPServerTransport({ sessionIdGenerator: undefined, enableJsonResponse: true });
  res.on("close", () => { void server.close(); });
  try {
    await server.connect(transport);
    await transport.handleRequest(req, res);
  } catch {
    if (!res.headersSent) res.writeHead(500).end();
  }
});
http.listen(port, "127.0.0.1");
