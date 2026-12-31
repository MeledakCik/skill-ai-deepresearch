"""Counting instructions and response contracts. No answers or derived counts are sent to the model."""
import json
import re
import sys

RULES = {
    "bands": "Process one case. Cross out inactive rows and null scores. Keep all other rows including repeats. "
             "Label each remaining score L if below the lower bound, H if above the upper bound, M otherwise. "
             "Tally L, M, H in that order. Check M by subtracting L and H from the eligible row count.",
    "membership": "Work on one case. Ignore null. For each distinct string mark its presence in A, B, C with three bits. "
                  "Case and leading zeros matter. Repeats do not change bits. Count 100 for A only. Count 110 and 111 "
                  "for A and B. Count 110, 101, 011 and 111 for at least two lists. Each distinct key counts at most once per field.",
    "classify": "Filter ineligible rows first. Keep duplicate rows unless distinct counting was requested. "
                "Check equality at each boundary. Tally each predicate separately. Reconcile totals only for disjoint, exhaustive buckets.",
    "compare": "For each pair mark >, < or =. Count each class separately. All counts must sum to the number of pairs. Start fresh for each ID.",
    "exclusive": "Check each pair once for left only, right only, both or neither. Apply the requested test for each field. "
                 "Neither may have its own stricter definition. Do not allocate every row to a requested count.",
    "sets": "Build one membership table per case, one entry per distinct key. Preserve type, case and leading zeros. "
            "A repeated key contributes once per group. Apply the stated null policy. Count overlaps once, even across three groups.",
    "two_sets": "Make one membership table, one entry per distinct value. Mark whether it occurs on each side ignoring repeat occurrences. "
                "Tally left only, right only and both separately. Check each side total.",
    "grouped": "Separate parent keys from member keys. Deduplicate within each parent. For a shared member, count distinct parents, "
               "not repeated mentions. Apply exclusions independently for each requested output.",
    "round": "First distinguish rounding per item from rounding the total. For a positive divisor, add one to the integer quotient "
             "only when the remainder is positive. Check exact multiples separately.",
}
FORMAT = ("Return each input ID exactly once. Keep the requested field order and types, including zero. "
          "No extra keys, prose or code fences in a JSON-only response.")
CUE = "Check row vs unique key, boundaries and field order."
SET_WORDS = re.compile(r"\b(?:distinct|unique|union|intersection|duplicates?|shared keys?|deduplicat\w*|"
                       r"unik|duplikat|irisan|himpunan|gabungan kode|anggota bersama|kode berbeda)\b", re.I)
COUNT_WORDS = re.compile(r"\b(?:counts?|tally|how many|below|above|fewer than|at least|at most|threshold|"
                         r"jumlah baris|berapa banyak|paling sedikit|maksimal|kurang dari|lebih dari|setidaknya|"
                         r"tepat pada|frekuensi|ambang|batas nilai|berapa yang|berapa kali)\b|[<>]=?|[≤≥]", re.I)


def select(text, method, variant=None):
    if variant is not None:
        valid = {"classify": ("compare", "exclusive", "classify", "bands"),
                 "sets": ("two_sets", "grouped", "sets", "membership")}
        if variant not in valid.get(method, (method,)) or variant not in RULES:
            raise ValueError("Incompatible counting variant")
        return variant
    if method == "sets":
        if re.search(r"\b(?:parents?|dependencies|dependency|induk|dependensi)\b", text, re.I):
            return "grouped"
        if re.search(r"\b(?:only left|only on left|left.only|hanya kiri)\b", text, re.I):
            return "two_sets"
    if method == "classify":
        if re.search(r"\b(?:draws?|ties|seri|menang|wins)\b", text, re.I):
            return "compare"
        if re.search(r"\b(?:neither|exclusive|a-only|eksklusif)\b", text, re.I):
            return "exclusive"
    return method


def instructions(text, method, fallback, variant=None):
    rule = RULES.get(select(text, method, variant), fallback)
    return rule + " " + FORMAT


def labels(ids):
    if (type(ids) is not list or not 1 <= len(ids) <= 50 or
            not all(type(k) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", k) for k in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("Expected 1 to 50 distinct case IDs")
    return ids


def schema(ids, width=3):
    """Opt-in for tasks with a known integer vector per ID. Never invent missing values."""
    if type(width) is not int or not 1 <= width <= 32:
        raise ValueError("Invalid number of fields")
    names = labels(ids)
    return dict(type="object", properties={
        k:dict(type="array", items=dict(type="integer"), minItems=width, maxItems=width)
        for k in names}, required=list(names), additionalProperties=False)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate key")
    return obj


def parse(raw, ids, width=3):
    spec = schema(ids, width)
    data = json.loads(raw, object_pairs_hook=unique_object)
    if type(data) is not dict or data.keys() != spec["properties"].keys():
        raise ValueError("Missing or unexpected result ID")
    if not all(type(row) is list and len(row) == width and all(type(v) is int for v in row) for row in data.values()):
        raise ValueError("Incorrect field count or type")
    return {k:data[k] for k in ids}


def bands(rows, lower, upper):
    """Count active, scored rows below, within (inclusive) and above an integer range."""
    if type(rows) is not list or type(lower) is not int or type(upper) is not int or lower > upper:
        raise ValueError("Expected rows and ordered integer bounds")
    result = [0, 0, 0]
    for row in rows:
        if (type(row) is not list or len(row) != 2 or type(row[0]) is not bool or
                (row[1] is not None and type(row[1]) is not int)):
            raise ValueError("Expected [boolean, integer or null]")
        active, value = row
        if active and value is not None:
            result[0 if value < lower else 2 if value > upper else 1] += 1
    return result


def membership(groups):
    """Count A only, A and B (including C), and membership of at least two lists."""
    if type(groups) is not dict or groups.keys() != {"A", "B", "C"}:
        raise ValueError("Expected lists A, B and C")
    table = {}
    for name, values in groups.items():
        if type(values) is not list:
            raise ValueError("Expected list")
        for key in values:
            if key is None:
                continue
            if type(key) is not str:
                raise ValueError("Use string keys or null")
            table.setdefault(key, set()).add(name)
    return [sum(names == {"A"} for names in table.values()),
            sum({"A", "B"} <= names for names in table.values()),
            sum(len(names) >= 2 for names in table.values())]


def verify(raw, inputs, ids):
    """Opt-in external recomputation, limited to the two documented triple definitions."""
    answers = parse(raw, ids)
    if type(inputs) is not dict or type(inputs.get("cases")) is not dict or set(inputs["cases"]) != set(ids):
        raise ValueError("Require one input per case ID")
    if inputs.get("method") == "bands" and set(inputs) == {"method", "cases", "lower", "upper"}:
        expected = {k: bands(rows, inputs["lower"], inputs["upper"]) for k, rows in inputs["cases"].items()}
    elif inputs.get("method") == "membership" and set(inputs) == {"method", "cases"}:
        expected = {k: membership(rows) for k, rows in inputs["cases"].items()}
    else:
        raise ValueError("Unknown method or unexpected parameters")
    return {k: [i+1 for i, (a,b) in enumerate(zip(answers[k], expected[k])) if a != b]
            for k in ids if answers[k] != expected[k]}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="+")
    parser.add_argument("--width", type=int, default=3)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--validate", action="store_true")
    mode.add_argument("--verify", type=argparse.FileType("r", encoding="utf-8-sig"), metavar="INPUTS")
    args = parser.parse_args()
    try:
        if args.verify:
            if args.width != 3 or args.verify is sys.stdin:
                parser.error("Verification needs a separate input file and three integer fields")
            with args.verify as stream:
                errors = verify(sys.stdin.read(), json.load(stream, object_pairs_hook=unique_object), args.ids)
            print(json.dumps(dict(format="valid", arithmetic="mismatch" if errors else "matched", fields=errors)))
            sys.exit(1 if errors else 0)
        elif args.validate:
            parse(sys.stdin.read(), args.ids, args.width)
            print(json.dumps({"format":"valid", "arithmetic":"unverified"}))
        else:
            print(json.dumps(schema(args.ids, args.width), indent=2))
    except ValueError as exc:
        parser.error(str(exc))
