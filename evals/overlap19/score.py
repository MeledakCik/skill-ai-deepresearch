"""Deterministically replay paired high-effort observations. No model grades its own answers."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from evals.overlap19 import ablation, collect, fixtures, long_lists
from evals.count19 import score as prior
from evals.field19.score import require
from evals.math19 import domain

HERE = fixtures.HERE


def expected(topic, item):
    # Set identities are independent of the production counter's per-key classification.
    if topic not in ("triple", "regions", "long"):
        return prior.expected(topic, item)
    a, b, c = (set(item["data"][k]) - {None} for k in "ABC")
    abc = a & b & c
    multi = (a & b) | (b & c) | (a & c)
    union = a | b | c
    if topic == "triple":
        return [len(abc), len(multi - abc), len(multi)]
    if topic == "long":
        return [len(union), len(multi), len(abc)]
    return [len((a & b)-c), len(c-(a | b)), len(union-multi)]


def records(folder, specs, prompt, size, versions):
    pairs, labels, names = {}, {}, set()
    for key, group, guide in specs():
        require(key not in names)
        names.add(key)
        row = prior.read_batch(folder, key, group, guide, "high", prompt=prompt, oracle=expected)
        versions.add(row["cli"])
        first = group["items"][0]["id"]
        require(labels.setdefault(first, group) == group)
        require(guide not in pairs.setdefault(first, {}))
        pairs[first][guide] = row
    require(len(names) == 2*size and len(pairs) == size)
    require({p.stem for p in folder.glob("*.json")} == names)
    require({p.stem for p in folder.glob("*.failures")} <= names)
    require(all(set(pair) == {True,False} for pair in pairs.values()))
    return [(labels[key], pair) for key, pair in pairs.items()]


def by_skill(rows):
    skills = {s:{} for s in sorted(domain.TASKS)}
    for group, pair in rows:
        topic = group["topic"]
        if topic not in (*collect.THREE, "domain", "limits"):
            continue
        for item in group["items"]:
            key = item["id"]
            name = item.get("skill", key)
            require(topic not in skills[name])
            skills[name][topic] = {
                mode: sum(pair[guide]["marks"][key][0]) if pair[guide]["valid"] else None
                for mode, guide in (("base", False), ("guide", True))}
    require(all(set(r) == {*collect.THREE, "limits", "domain"} for r in skills.values()))
    return skills


def separate(folder, challenge, versions):
    individual = []
    keys = set()
    for key, group, guided in long_lists.specs(single=True):
        require(key not in keys and guided and len(group["items"]) == 1)
        keys.add(key)
        item = prior.read_batch(folder, key, group, True, "high", prompt=collect.request, oracle=expected)
        versions.add(item["cli"])
        individual.append(item)
    require(len(keys) == 37 and keys == {p.stem for p in folder.glob("*.json")})
    require({p.stem for p in folder.glob("*.failures")} <= keys)
    batch, a = prior.summarize([pair[True] for _, pair in challenge])
    single, b = prior.summarize(individual)
    require(a.keys() == b.keys())
    return dict(batch=batch, single=single, gains=sum(b[k] and not a[k] for k in a),
                losses=sum(a[k] and not b[k] for k in a))


def report(folder):
    require(fixtures.frozen() == fixtures.build())
    require([g for _,g,guide in long_lists.specs() if guide] == long_lists.build())
    versions = set()
    primary = records(folder, collect.specs, collect.request, 76, versions)
    challenge = records(folder / "long", long_lists.specs, collect.request, 13, versions)
    follow_up = separate(folder / "single", challenge, versions)
    schema = records(folder / "schema", ablation.specs, ablation.request, 5, versions)
    require(len(versions) == 1)
    full = primary + challenge
    ids = [item["id"] for group,_ in full for item in group["items"]]
    require(len(ids) == len(set(ids)) == 726)
    skills = by_skill(full)
    legacy = [(g,pair) for g,pair in primary if g["split"] not in {"domain","new","fresh"}]
    sections = {
        "main": prior.compare([pair for _,pair in legacy]),
        "project": prior.compare([pair for g,pair in legacy if g["split"] == "project"]),
        "fresh": prior.compare([pair for g,pair in primary if g["split"] == "fresh"]),
    }
    topics = {topic: prior.compare([pair for g,pair in full if g["topic"] == topic])
              for topic in sorted({g["topic"] for g,_ in full})}
    for name in (*collect.THREE, "domain", "limits"):
        sections[name] = topics[name]
        for mode in ("base","guide"):
            result = sections[name][mode]
            require(result["cases"] == 37)
            require(result["correct"] == sum(v[name][mode] == 3 for v in skills.values()))
            require(result["fields"] == sum(v[name][mode] or 0 for v in skills.values()))
    require([sections[s]["base"]["cases"] for s in ("main","project","fresh")] == [504,108,74])
    require([g for g,_ in schema] == [g for g,_ in primary if g["topic"] == "membership"])
    strict = prior.compare([pair for _,pair in schema])
    strict["text"], strict["schema"] = strict.pop("base"), strict.pop("guide")
    valid = strict["comparable"]
    valid["text"], valid["schema"] = valid.pop("base"), valid.pop("guide")
    return dict(version="19.4.0", model=collect.previous.MODEL, effort="high", cli=versions.pop(),
                holdout_sha256=(HERE / "holdout.sha256").read_text().strip(),
                long_sha256=(HERE / "long.sha256").read_text().strip(),
                sections=sections, schema_test=strict, follow_up=follow_up, topics=topics, skills=skills)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=Path, default=HERE / "runs")
    parser.add_argument("--write", action="store_true")
    opts = parser.parse_args()
    data = report(opts.runs)
    out = HERE / "report.json"
    if opts.write:
        out.write_bytes((json.dumps(data, indent=2)+"\n").encode())
    require(prior.previous.read(out) == data)
    for s, p in data["sections"].items():
        print(s, p["base"]["correct"], p["guide"]["correct"], p["base"]["cases"], p["comparable"])
    print("Previous prompt with / without schema",
          data["schema_test"]["schema"]["correct"], data["schema_test"]["text"]["correct"])
