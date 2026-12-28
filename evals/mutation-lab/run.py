"""Check that focused policy regressions detect deliberate local mutations."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
EVALS = HERE.parent
MUTATIONS = {
    "tenant_boundary": ("identity.tenant == tenant", "True"),
    "scope_grant": ("(identity, scope) in self.grants", "True"),
    "approval_binding": ("elif approval != self._binding(identity, tenant, key, value, operation) or approval not in self.approvals:", "elif False:"),
    "operation_conflict": ("elif (tenant, operation) in self.receipts and self.receipts[(tenant, operation)] != (key, value):", "elif False:"),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    original = (EVALS / "runtime-policy/policy.py").read_text(encoding="utf8")
    test = (EVALS / "test_runtime_policy.py").read_text(encoding="utf8")
    rows = []
    for name, source in [("baseline", original)] + [
        (name, original.replace(old, new, 1)) for name, (old, new) in MUTATIONS.items()
    ]:
        if name != "baseline" and source == original:
            raise SystemExit("Mutation anchor missing: " + name)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evals"
            (root / "runtime-policy").mkdir(parents=True)
            (root / "runtime-policy/policy.py").write_text(source, encoding="utf8")
            (root / "test_runtime_policy.py").write_text(test, encoding="utf8")
            proc = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover",
                                   "-s", str(root), "-p", "test_runtime_policy.py"],
                                  capture_output=True, timeout=30)
        rows.append({"name": name, "passed": proc.returncode == 0,
                     "detected": name != "baseline" and proc.returncode != 0})
    report = {"scope": "Four hand-selected policy mutations in disposable copies", "results": rows}
    output = json.dumps(report, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf8") as f:
            f.write(output)
    print(output)
    return 0 if rows[0]["passed"] and all(r["detected"] for r in rows[1:]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
