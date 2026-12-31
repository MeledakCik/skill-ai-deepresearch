"""Freeze public regressions and generated multilingual cases before collecting responses."""
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.field19 import run

# ID, English, mixed. Data is synthetic. Each output has three integer components.
TASKS = {
    "ranks": ("classify", "Pasangan nilai. Hitung kiri menang, kanan menang, seri.",
              "Count left wins, right wins and draws in score pairs.",
              "Untuk score pairs, hitung left wins, right wins, ties."),
    "distinct": ("sets", "Dua daftar kode. Hitung kode unik hanya kiri, hanya kanan, di keduanya.",
                 "Two code lists. Count unique codes only on left, only on right, in both.",
                 "Dua list kode. Hitung distinct left-only, right-only, shared."),
    "ceil": ("round", "Ukuran kiriman. Kapasitas kotak 7. Hitung total isi, jumlah kotak bila kiriman terpisah, dan bila digabung.",
             "Shipment sizes. Box capacity 7. Return total items, boxes if packed separately, boxes if pooled.",
             "Ukuran shipment. Kapasitas 7 per box. Hitung total items, box terpisah, box gabungan."),
    "ratio": ("ratio", "Angka persen lama dan baru. Kembalikan perubahan poin persentase, perubahan relatif dalam persen, sisa menuju 100 dari angka baru.",
              "Old and new percent rates. Return percentage point difference, relative percent change, points left to reach 100 from new.",
              "Rate lama dan baru (%). Cari delta pp, relative change (%), gap rate baru ke 100."),
    "net": ("balance", "Baris pemasukan dan pengeluaran. Hitung total masuk, total keluar, saldo bersih.",
            "Rows of credits and debits. Return total credits, total debits, net balance.",
            "Baris credit dan debit. Hitung total credit, total debit, net balance."),
    "time": ("units", "Jam, menit, detik sebagai durasi. Cari total detik, menit penuh, sisa detik.",
             "Duration in hours, minutes, seconds. Return total seconds, whole minutes, leftover seconds.",
             "Durasi hours, minutes, seconds. Cari total seconds, menit penuh, sisa detik."),
    "cut": ("classify", "Durasi dalam ms. Hitung yang kurang dari 100, tepat 100, di atas 100.",
            "Durations in ms. Count values below 100, exactly 100, above 100.",
            "Latency ms. Hitung below 100, exactly 100, above 100."),
    "locale": ("locale", "Dua harga format Indonesia. Dalam sen hitung harga pertama, kedua, jumlah.",
               "Two prices written in Indonesian notation. Return the first, second and total in cents.",
               "Dua prices format Indonesia. Dalam cents hitung first, second, total."),
    "mean": ("stats", "Lima waktu. Hitung jumlah, rata-rata, median.",
             "Five times. Return sum, mean, median.", "Lima durasi. Hitung sum, mean, median."),
    "stock": ("balance", "Stok awal, unit per kotak, kotak terjual. Cari unit terjual, stok akhir, kotak penuh tersisa.",
              "Initial inventory, units per box, boxes sold. Return units sold, inventory left, full boxes left.",
              "Stok awal, units per box, boxes sold. Hitung units sold, sisa stok, full boxes tersisa."),
    "weighted": ("stats", "Pasangan nilai dan bobot. Hitung total bobot, jumlah nilai kali bobot, rata-rata tertimbang.",
                 "Value and weight pairs. Return total weight, sum of products, weighted mean.",
                 "Pasangan value dan weight. Hitung total weight, sum of products, weighted mean."),
}
RESERVED = {"weighted", "stock"}
LEGACY = dict(ci="classify", diff="balance", deps="sets", zip="classify", budget="round", pairs="classify")
LANG = ("id", "en", "mix")


def sample(topic, rng):
    def ints(n, stop=100):
        return [rng.randrange(stop) for _ in range(n)]
    if topic == "ranks":
        return [ints(2, 5) for _ in range(8)]
    if topic == "distinct":
        return [ints(6, 10), ints(7, 10)]
    if topic == "ceil":
        return ints(5, 81)
    if topic == "ratio":
        return rng.choice([[x, y] for x in (5, 10, 20, 25, 40, 50, 80)
                           for y in range(101) if 100*y % x == 0 and x != y])
    if topic == "net":
        return [ints(2, 801) for _ in range(4)]
    if topic == "time":
        return [rng.randrange(25), *ints(2, 60)]
    if topic == "cut":
        values = [100, 99, 101] + [95+n for n in ints(7, 11)]
        rng.shuffle(values)
        return values
    if topic == "locale":
        return [f"{x//100:,}".replace(",", ".") + f",{x%100:02d}" for x in
                (rng.randrange(100000, 999999), rng.randrange(100000, 999999))]
    if topic == "mean":
        values = ints(4)
        return values + [rng.randrange(20)*5 + (-sum(values)) % 5]
    if topic == "stock":
        size = rng.randint(2, 17)
        sold = rng.randint(1, 20)
        return [sold * size + rng.randrange(100), size, sold]
    if topic == "weighted":
        while True:
            pairs = [[rng.randint(1, 50), rng.randint(1, 5)] for _ in range(3)]
            if sum(x*w for x, w in pairs) % sum(w for x, w in pairs) == 0:
                return pairs
    raise ValueError(topic)


def build(seed=192037, reserved_only=False):
    rng = random.Random(seed)
    groups = []
    if not reserved_only:
        list(run.batches())  # validate the original lock
        for g in json.loads((run.HERE / "cases.json").read_bytes()):
            for n in (0, 9):
                groups.append(dict(topic=g["topic"], lang="en", split="project", method=LEGACY[g["topic"]],
                                   instruction=g["instruction"], items=g["items"][n:n+9]))
    for topic, (method, *instructions) in TASKS.items():
        if reserved_only and topic not in RESERVED:
            continue
        seen = set()
        for lang, instruction in zip(LANG, instructions):
            items = []
            while len(items) < 12:
                data = sample(topic, rng)
                key = json.dumps(data)
                if key not in seen:
                    items.append(dict(id=f"{topic}-{lang}-{len(items)+1:02}", data=data))
                    seen.add(key)
            groups.append(dict(topic=topic, method=method, lang=lang, instruction=instruction,
                               split="reserved" if topic in RESERVED else "synthetic", items=items))
    rng.shuffle(groups)
    return groups


def load():
    raw = (HERE / "cases.json").read_text("utf8")
    if run.digest(raw) != (HERE / "cases.sha256").read_text().strip():
        raise ValueError("Changed inputs")
    return json.loads(raw, object_pairs_hook=run.unique)


if __name__ == "__main__":
    raw = json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n"
    with (HERE / "cases.json").open("xb") as out:
        out.write(raw.encode())
    with (HERE / "cases.sha256").open("xb") as out:
        out.write((run.digest(raw)+"\n").encode())
    print(sum(len(g["items"]) for g in load()), run.digest(raw))
