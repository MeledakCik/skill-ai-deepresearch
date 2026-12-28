"""Run the four local stdio SDK pairings without external services."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    node = shutil.which("node")
    if not node:
        raise SystemExit("Node.js is required")
    servers = {"python": [sys.executable, str(HERE / "server.py")],
               "typescript": [node, str(HERE / "server.mjs")]}
    clients = {"python": [sys.executable, str(HERE / "client.py")],
               "typescript": [node, str(HERE / "client.mjs")]}
    rows = []
    for client, command in clients.items():
        for server, target in servers.items():
            try:
                proc = subprocess.run(command + target, capture_output=True, text=True,
                                      encoding="utf8", errors="replace", timeout=40, cwd=HERE)
                report = json.loads(proc.stdout.strip().splitlines()[-1]) if proc.returncode == 0 else {}
                passed = proc.returncode == 0 and report.get("status") == "pass"
            except (subprocess.TimeoutExpired, OSError, ValueError, IndexError):
                passed = False
            rows.append({"client": client, "server": server, "transport": "stdio",
                         "status": "pass" if passed else "fail"})
    package = json.loads((HERE / "node_modules/@modelcontextprotocol/sdk/package.json").read_text(encoding="utf8"))
    result = {"python_sdk": version("mcp"), "typescript_sdk": package["version"],
              "scope": "Local stdio discovery, allowed read and denied tenant",
              "limitations": "No HTTP OAuth, cancellation or production interoperability coverage",
              "rows": rows}
    data = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf8") as file:
            file.write(data)
    print(data)
    return 0 if all(row["status"] == "pass" for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
