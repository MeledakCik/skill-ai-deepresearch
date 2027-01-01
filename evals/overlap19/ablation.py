"""Repeat the prior three-list instruction with and without the host's response schema."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from evals.overlap19 import fixtures
from evals.count19 import collect as previous


def specs(single=False):
    if single:
        raise ValueError("Require paired batches")
    groups = [g for g in fixtures.groups() if g["topic"] == "membership"]
    for n, group in enumerate(groups):
        for strict in (bool(n % 2), not bool(n % 2)):
            yield group["items"][0]["id"] + ("-strict" if strict else "-text"), group, strict


def request(group, strict):
    text, schema = previous.request(group, True)
    return text, schema if strict else None


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    opt = p.parse_args()
    previous.collect(opt.out, 1, effort="high", cases=specs, prompt=request)
