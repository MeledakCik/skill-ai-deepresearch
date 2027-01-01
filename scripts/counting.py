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
HIGH_CHECK = ("No tools. Reset for each case. Check each result against the original inputs "
              "and the requested field order.")
HIGH_THREE = ("No tools. For each case mark the lists containing each distinct key once. Keep case and leading "
              "zeros. Separate keys in all three from keys in exactly two. Include the former once in 'at least two'. "
              "Check each requested field in order.")
SET_WORDS = re.compile(r"\b(?:distinct|unique|union|intersection|duplicates?|shared keys?|deduplicat\w*|"
                       r"unik|duplikat|irisan|himpunan|gabungan kode|anggota bersama|kode berbeda)\b", re.I)
COUNT_WORDS = re.compile(r"\b(?:counts?|tally|how many|below|above|fewer than|at least|at most|threshold|"
                         r"jumlah baris|berapa banyak|paling sedikit|maksimal|kurang dari|lebih dari|setidaknya|"
                         r"tepat pada|frekuensi|ambang|batas nilai|berapa yang|berapa kali)\b|[<>]=?|[≤≥]", re.I)
THREE_LISTS = re.compile(
    r"\b(?:(?:three|all three|3|ketiga|tiga)\s+(?:sets?|lists?|exports?|groups?|daftar|himpunan|kelompok)|"
    r"(?:sets?|lists?|groups?|daftar|himpunan|kelompok|irisan|intersection of)\s+a\s*,\s*b\s*,?\s*(?:and\s+|dan\s+|&\s*)?c|"
    r"a\s*∩\s*b\s*∩\s*c)\b",
    re.I)
DISTINCT_COUNT = re.compile(r"\b(?:overlap|intersect\w*|common (?:keys?|codes?)|in all three|"
                            r"exactly (?:two|one)|at least two|tepat (?:dua|satu)|minimal dua|setidaknya dua|"
                            r"muncul di|ada di|kode yang sama)\b", re.I)
AMBIGUOUS_TWO = re.compile(r"\b(?:in (?:two|2) (?:of (?:the )?(?:three|3) )?(?:lists|sets|groups)|"
                           r"di (?:dua|2) (?:dari (?:tiga|3) )?(?:daftar|himpunan|kelompok))\b", re.I)
NON_LITERAL = re.compile(r"\b(?:case[- ]insensitive|ignore case|fold case|lowercase|uppercase|"
                         r"strip leading zeros|abaikan (?:perbedaan )?huruf|tanpa membedakan|"
                         r"tidak peka|hapus nol di depan|samakan kapitalisasi)\b", re.I)


def three_lists(text):
    """Route unique membership questions only. Three lists of numbers can also be summed."""
    return bool(THREE_LISTS.search(text) and
                ("∩" in text or SET_WORDS.search(text) or DISTINCT_COUNT.search(text) or AMBIGUOUS_TWO.search(text)))


def ambiguous_pair(text):
    """A bare 'in two lists' can include or exclude triple matches."""
    if not three_lists(text):
        return False
    for match in AMBIGUOUS_TWO.finditer(text):
        before, after = text[:match.start()].strip(), text[match.end():].strip(" ,")
        if not (re.search(r"\b(?:only|exactly|hanya|tepat)$", before, re.I)
                or re.match(r"(?:only|exactly|including|excluding|saja|termasuk|kecuali)\b", after, re.I)):
            return True
    return False


def select(text, method, variant=None):
    if method == "sets" and variant == "overlap":
        return variant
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
    selected = select(text, method, variant)
    rule = HIGH_THREE if selected == "overlap" else RULES.get(selected, fallback)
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


def regions(groups):
    """Count each string once in exactly one of the seven nonempty regions."""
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
    counts = dict.fromkeys(("a", "b", "c", "ab", "ac", "bc", "abc"), 0)
    for names in table.values():
        counts["".join(sorted(names)).lower()] += 1
    return counts


def overlap(groups, fields):
    """Select counts in the caller's exact order. Null is excluded. Strings are never coerced."""
    parts = regions(groups)
    one = parts["a"] + parts["b"] + parts["c"]
    two = parts["ab"] + parts["ac"] + parts["bc"]
    three = parts["abc"]
    totals = {key + "_only": parts[key] for key in ("a", "b", "c", "ab", "ac", "bc")}
    totals.update({key: parts[key] + three for key in ("ab", "ac", "bc")})
    totals.update(abc=three, exactly_one=one, exactly_two=two, at_least_two=two+three, union=one+two+three)
    if (type(fields) is not list or not fields or any(type(f) is not str or f not in totals for f in fields)
            or len(fields) != len(set(fields))):
        raise ValueError("Specify distinct supported overlap fields in output order")
    return [totals[key] for key in fields]


def membership(groups):
    """Original 19.3 field order."""
    return overlap(groups, ["a_only", "ab", "at_least_two"])


def verify(raw, inputs, ids, width=3):
    """External recomputation only. Never pass its output to a model under evaluation."""
    answers = parse(raw, ids, width)
    if type(inputs) is not dict or type(inputs.get("cases")) is not dict or set(inputs["cases"]) != set(ids):
        raise ValueError("Require one input per case ID")
    if inputs.get("method") == "overlap" and set(inputs) == {"method", "cases", "fields"}:
        if type(inputs["fields"]) is not list or len(inputs["fields"]) != width:
            raise ValueError("Expected one field name per result")
        expected = {k: overlap(rows, inputs["fields"]) for k, rows in inputs["cases"].items()}
    elif width != 3:
        raise ValueError("Bands and membership require three fields")
    elif inputs.get("method") == "bands" and set(inputs) == {"method", "cases", "lower", "upper"}:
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
            if args.verify is sys.stdin:
                parser.error("Verification needs a separate input file")
            with args.verify as stream:
                errors = verify(sys.stdin.read(), json.load(stream, object_pairs_hook=unique_object), args.ids, args.width)
            print(json.dumps(dict(format="valid", arithmetic="mismatch" if errors else "matched", fields=errors)))
            sys.exit(1 if errors else 0)
        elif args.validate:
            parse(sys.stdin.read(), args.ids, args.width)
            print(json.dumps({"format":"valid", "arithmetic":"unverified"}))
        else:
            print(json.dumps(schema(args.ids, args.width), indent=2))
    except ValueError as exc:
        parser.error(str(exc))
