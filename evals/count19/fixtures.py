"""Unseen arithmetic fixtures. Freeze before editing the routing or instructions."""
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.field19 import run
from evals.math19 import suite, domain


def generate():
    rng = random.Random(193037)
    groups = []
    for topic, method, goal in [
        ("limits", "classify", "Rows are [active, score]. Among active rows with a non-null score count "
         "[score below 0, score from 0 through 3 inclusive, score above 3]. Keep repeated rows."),
        ("membership", "sets", "Kunci punya tiga daftar kode A,B,C. Untuk setiap kasus hitung jumlah kode unik "
         "[hanya di A, di A dan B termasuk yang juga di C, di minimal dua daftar]. "
         "Abaikan null. Kode peka huruf besar kecil."),
    ]:
        items = []
        for i, skill in enumerate(sorted(domain.TASKS)):
            if topic == "limits":
                data = [[True,0], [True,3], [False,4], [True,None]]
                data.extend([[rng.choice([True,True,False]), rng.randint(-3,6)] for _ in range(5)])
                data.append([True, rng.choice([0,3])])
                rng.shuffle(data)
            else:
                pool = ["P", "p", "Q", "R", "01", "1", "S", None]
                data = {key:rng.choices(pool,k=5) for key in "ABC"}
                data["A"][0] = data["A"][1] = rng.choice(pool[:-1])
            items.append(dict(id=f"{topic}-{i+1:02d}", skill=skill, data=data))
        for pos in range(0,37,8):
            groups.append(dict(topic=topic, method=method, split="new", instruction=goal, items=items[pos:pos+8]))
    return groups


def frozen():
    raw = (HERE / "new.json").read_text("utf8")
    if run.digest(raw) != (HERE / "new.sha256").read_text().strip():
        raise ValueError("New arithmetic inputs changed")
    return json.loads(raw, object_pairs_hook=run.unique)


def groups():
    for group in suite.load():
        yield group
    for _, g, guide in domain.cases():
        if not guide:
            yield dict(g, topic="domain", method="domain", split="domain")
    yield from frozen()


if __name__ == "__main__":
    text = json.dumps(generate(), ensure_ascii=False, separators=(",", ":")) + "\n"
    with (HERE / "new.json").open("xb") as stream:
        stream.write(text.encode())
    with (HERE / "new.sha256").open("xb") as stream:
        stream.write((run.digest(text)+"\n").encode())
    print(len(list(groups())), run.digest(text))
