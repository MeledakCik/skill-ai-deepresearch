"""Paired high-effort retest. No schema, answer key or derived features in either condition."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from evals.overlap19 import fixtures
from evals.count19 import collect as previous
from evals.field19 import run
from scripts import counting

THREE = ("membership", "triple", "regions", "long")


def specs(single=False):
    if single:
        raise ValueError("Require paired batches")
    for i, group in enumerate(fixtures.groups()):
        for guided in (bool(i % 2), not bool(i % 2)):
            yield group["items"][0]["id"] + ("-guide" if guided else "-base"), group, guided


def request(group, guided):
    hint = counting.HIGH_THREE if group["topic"] in THREE else counting.HIGH_CHECK
    return run.prompt(group, group["items"], guided, override=hint if guided else ""), None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, choices=(1,2,3), default=2)
    opt = parser.parse_args()
    previous.collect(opt.out, opt.workers, effort="high", cases=specs, prompt=request)
