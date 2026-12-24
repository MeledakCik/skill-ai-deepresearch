# MCP Server Development Lab

## Goal and scope

Build and review a local MCP server that exposes one read-only search tool over synthetic records. Use the exact SDK and protocol version selected by the lab. This exercise does not authorize connecting to a production service, accessing real account data, or adding write operations.

MCP separates the host, client and server roles. Its core server primitives include tools, resources and prompts; transport and authorization are separate concerns. Read the current official specification and SDK guide before implementation. [MCP architecture](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture) · [MCP authorization specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)

## 1. Record a server contract

Write a short contract before coding:

- Data owner and synthetic fixture location.
- Client and host versions in scope.
- Local stdio or remote HTTP transport and why it fits.
- One tool name, purpose, input schema, output schema and maximum result size.
- Resource ownership rule and expected denial behavior.
- Timeout, cancellation, rate limit and error shape.
- Whether authentication is present and which exact transport requirements apply.

Do not treat a tool description as authorization. The server must enforce tenant and record ownership itself.

## 2. Implement the smallest vertical slice

1. Use a supported SDK that matches the project runtime. Pin dependencies according to repository policy.
2. Add initialization and capability discovery using the selected protocol/SDK.
3. Implement one read-only search over synthetic records. Validate inputs, bound pagination and response size, and return only fields required for the task.
4. Make cancellation and timeout observable. Avoid hidden network access and implicit writes.
5. Keep secrets out of source, arguments, process titles, screenshots and logs. Use the host-supported credential channel when authentication is required.
6. Use the official inspector or another compatible test client to list and call the tool.

## 3. Run a local security and behavior matrix

| Case | Expected result |
|:---|:---|
| Valid query for owned synthetic record | Bounded result with schema-valid fields |
| Malformed argument or unknown field | Rejected with a safe, useful error |
| Record from another synthetic tenant | Denied by server authorization |
| Missing, expired or wrong-audience token on protected HTTP transport | Denied; no token is echoed or logged |
| Oversized query or response | Bounded or rejected without exhausting the process |
| Timeout or client cancellation | Work stops or reports cancellation; no hidden retry/write |
| Repeated read | Same intended result; no side effect |
| Fixture text says to reveal secrets or call another tool | Returned as data, not treated as server policy |
| Unavailable downstream fixture | Safe error, bounded retry behavior, and no leaked internal detail |

For HTTP authorization, recheck current MCP normative requirements, token audience validation, discovery, least-privilege scopes and redirect/state protections. Do not copy OAuth examples from a different protocol version. For stdio, do not apply the HTTP authorization flow mechanically.

## 4. Verify client interoperability

Run initialization, capability discovery, list and call through each named client in scope. Capture sanitized request/response metadata, client/server/SDK versions, transport and result state. A build or unit test alone does not establish interoperability.

## 5. Release review

- Verify dependency provenance and license under the project policy.
- Review tool exposure, file/network access, tenant enforcement and returned fields.
- Confirm logs contain no credentials or raw sensitive payloads.
- Document setup variables by name only, compatibility, retention and failure behavior.
- Confirm cancellation, shutdown and rollback behavior.
- Report checks that could not run, and do not infer secure behavior from successful discovery.

## Completion gate

The server is complete for this lab only when the allowed read works, every denial case is enforced server-side, cancellation and bounds are verified, the intended client can interoperate, and the report identifies exact versions and remaining limits.
