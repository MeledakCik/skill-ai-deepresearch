"""Frozen high-effort tasks. Keep generation separate from prompts and grading."""
import json
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.count19 import fixtures as prior
from evals.field19 import run
from evals.math19 import domain


def build():
    rng = Random(194037)
    groups = []
    for topic, task in [
        ("triple", "Tiga daftar A, B dan C. Hitung banyak kode unik [ada di ketiga daftar, ada di tepat dua "
         "daftar, ada di setidaknya dua daftar]. Abaikan null. Bedakan huruf besar dan kecil. Pertahankan nol di depan."),
        ("regions", "Three lists A, B and C. Count distinct codes [in A and B but not C, in C only, in exactly one "
         "list]. Ignore null. Preserve case and leading zeros."),
    ]:
        items = []
        for i, name in enumerate(sorted(domain.TASKS)):
            pool = ["P","p","x","X","07","7","B","D","M",None]
            lists = {k: rng.choices(pool, k=rng.randint(3,7)) for k in "ABC"}
            if i % 4 == 0:
                for values in lists.values():
                    values[0] = "07"
            if i % 4 == 1:
                lists["B"][0:2] = ["7", "7"]
                lists["C"][0:2] = ["07", None]
            if i % 4 == 2:
                lists["A"][0:3] = ["x","X","X"]
                lists["B"][0:2] = ["x", "X"]
            if i in (3, 15, 27):
                lists["ABC"[i//12]] = []
            items.append(dict(id=f"{topic}-{i+1:02d}", skill=name, data=lists))
        for i in range(0,37,5):
            groups.append(dict(topic=topic, method="sets", split="fresh", instruction=task, items=items[i:i+5]))
    return groups


def frozen():
    text = (HERE / "holdout.json").read_text("utf8")
    if run.digest(text) != (HERE / "holdout.sha256").read_text().strip():
        raise ValueError("Modified holdout")
    return json.loads(text, object_pairs_hook=run.unique)


def groups():
    reused = list(prior.groups())
    for topic in ("membership", "domain"):
        yield from (g for g in reused if g["topic"] == topic)
    yield from frozen()
    yield from (g for g in reused if g["topic"] not in ("membership", "domain"))


if __name__ == "__main__":
    text = json.dumps(build(), separators=(",", ":"), ensure_ascii=False) + "\n"
    with (HERE / "holdout.json").open("xb") as f:
        f.write(text.encode())
    with (HERE / "holdout.sha256").open("xb") as f:
        f.write((run.digest(text)+"\n").encode())
    print(run.digest(text), len(list(groups())))
