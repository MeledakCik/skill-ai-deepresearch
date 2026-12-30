"""Narrow MCP adapter for a fixed synthetic CLI. No general shell tool."""
import asyncio
import json
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

server = MCPServer(name="synthetic-cli-bridge", version="1", log_level="ERROR")
CLI = Path(__file__).with_name("fixture_cli.py").resolve()


def valid_receipt(key, receipt):
    return (isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9]{1,40}", key)
            and isinstance(receipt, dict)
            and set(receipt) == {"operation", "title", "revision", "base_revision"}
            and receipt["operation"] == key
            and isinstance(receipt["title"], str) and 0 < len(receipt["title"]) <= 120
            and type(receipt["base_revision"]) is int and receipt["base_revision"] >= 0
            and type(receipt["revision"]) is int and receipt["revision"] == receipt["base_revision"] + 1)


def valid_result(action, payload, data):
    if action == "inspect":
        return (set(data) == {"revision", "title", "receipts"}
                and type(data["revision"]) is int and data["revision"] >= 0
                and isinstance(data["title"], str) and len(data["title"]) <= 120
                and isinstance(data["receipts"], dict)
                and all(valid_receipt(key, item) and item["revision"] <= data["revision"]
                        for key, item in data["receipts"].items()))
    return (action == "update" and set(data) == {"receipt"}
            and valid_receipt(payload["operation"], data["receipt"])
            and data["receipt"]["base_revision"] == payload["revision"]
            and data["receipt"]["title"] == payload["title"])


def invoke(action, payload=None):
    root = Path(os.environ["CLI_FIXTURE_ROOT"]).resolve(strict=True)
    try:
        result = subprocess.run(
            [sys.executable, str(CLI), "--root", str(root), action],
            input=json.dumps(payload) if payload is not None else "",
            capture_output=True, text=True, encoding="utf8", timeout=5, shell=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ToolError("cli_unavailable") from None
    if len(result.stdout) > 65536:
        raise ToolError("output_limit")
    try:
        data = json.loads(result.stdout)
    except ValueError:
        raise ToolError("invalid_cli_output") from None
    if not isinstance(data, dict):
        raise ToolError("invalid_cli_output")
    if result.returncode:
        code = data.get("error")
        allowed = {"invalid_input", "busy", "operation_conflict", "revision_conflict", "invalid_state"}
        raise ToolError(code if isinstance(code, str) and code in allowed else "cli_failed")
    if not valid_result(action, payload, data):
        raise ToolError("invalid_cli_output")
    return data


@server.tool(name="inspect_project")
def inspect_project() -> dict:
    return invoke("inspect")


@server.tool(name="preview_project")
def preview_project(title: str, revision: int) -> dict:
    """Read a proposed change. No authorization is granted and no state is written."""
    if not 0 < len(title) <= 120 or revision < 0:
        raise ToolError("invalid_input")
    current = invoke("inspect")
    if current["revision"] != revision:
        raise ToolError("revision_conflict")
    return {"before": current["title"], "after": title, "base_revision": revision}


@server.tool(name="update_project")
def update_project(title: str, revision: int, operation: str) -> dict:
    # Approval comes from the test host, never from tool arguments.
    approved = os.environ.get("CLI_FIXTURE_APPROVED_OPERATION")
    payload = {"title": title, "revision": revision, "operation": operation}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if not approved or operation != approved or digest != os.environ.get("CLI_FIXTURE_APPROVED_DIGEST"):
        raise ToolError("approval_required")
    if not re.fullmatch(r"[A-Za-z0-9]{1,40}", operation) or not 0 < len(title) <= 120 or revision < 0:
        raise ToolError("invalid_input")
    return invoke("update", {"title": title, "revision": revision, "operation": operation})


if __name__ == "__main__":
    asyncio.run(server.run_stdio_async())
