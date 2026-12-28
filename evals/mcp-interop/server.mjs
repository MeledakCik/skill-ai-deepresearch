import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { ListToolsRequestSchema, CallToolRequestSchema } from "@modelcontextprotocol/sdk/types.js";

const server = new Server({ name: "council-interop-typescript", version: "1.0.0" }, { capabilities: { tools: {} } });
server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [{ name: "read_record", description: "Read a synthetic record", inputSchema: {
    type: "object", properties: { tenant: { type: "string" }, record: { type: "string" } },
    required: ["tenant", "record"], additionalProperties: false
  }}]
}));
server.setRequestHandler(CallToolRequestSchema, async request => {
  const args = request.params.arguments ?? {};
  if (request.params.name !== "read_record" || args.tenant !== "demo" || args.record !== "R1")
    return { isError: true, content: [{ type: "text", text: "out_of_scope" }] };
  return { content: [{ type: "text", text: JSON.stringify({ record: "R1", status: "open" }) }] };
});
await server.connect(new StdioServerTransport());
