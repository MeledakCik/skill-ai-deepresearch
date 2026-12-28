"""Run local Streamable HTTP SDK pairings with synthetic authorization."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = Path(__file__).resolve().parent


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def status(url, token):
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=b'{"jsonrpc":"2.0","id":1,"method":"ping"}', headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    node = shutil.which("node")
    if not node:
        raise SystemExit("Node.js required")
    rows, auth = [], []
    for server in ("python", "typescript"):
        port = free_port()
        command = ([sys.executable, str(HERE / "http_server.py"), "--port", str(port)] if server == "python"
                   else [node, str(HERE / "http_server.mjs"), str(port)])
        proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=HERE)
        try:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and proc.poll() is None:
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=.3):
                        break
                except OSError:
                    time.sleep(.15)
            else:
                raise RuntimeError("server_start_failed")
            url = f"http://127.0.0.1:{port}/mcp"
            observed = {key: status(url, token) for key, token in (
                ("missing", None), ("wrong_audience", "wrong-audience"),
                ("invalid_issuer", "wrong-issuer"), ("missing_scope", "no-scope"))}
            auth.append({"server": server, "checks": observed,
                         "pass": observed == {"missing": 401, "wrong_audience": 401,
                                               "invalid_issuer": 401, "missing_scope": 403}})
            for client in ("python", "typescript"):
                cmd = ([sys.executable, str(HERE / "http_client.py"), url] if client == "python"
                       else [node, str(HERE / "http_client.mjs"), url])
                try:
                    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8",
                                       errors="replace", timeout=45, cwd=HERE)
                    ok = p.returncode == 0 and json.loads(p.stdout.strip().splitlines()[-1])["status"] == "pass"
                except (OSError, ValueError, KeyError, IndexError, subprocess.TimeoutExpired):
                    ok = False
                rows.append({"client": client, "server": server, "pass": ok})
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    sdk = json.loads((HERE / "node_modules/@modelcontextprotocol/sdk/package.json").read_text(encoding="utf8"))
    report = {"python_sdk": version("mcp"), "typescript_sdk": sdk["version"], "transport": "streamable-http",
              "scope": "Loopback static synthetic tokens, scope/tenant denial, client cancellation/recovery, idempotent write and receipt",
              "limitations": "No OAuth issuance or refresh; server-side cancellation not independently verified",
              "authorization": auth, "pairings": rows}
    data = json.dumps(report, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf8") as f:
            f.write(data)
    print(data)
    return 0 if all(r["pass"] for r in rows + auth) else 1


if __name__ == "__main__":
    raise SystemExit(main())
