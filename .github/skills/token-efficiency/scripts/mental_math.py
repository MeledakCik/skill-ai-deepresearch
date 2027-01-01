"""Bounded arithmetic instructions for hosts with an explicit no-tools request."""
import json
import re

if __package__:
    from . import counting
else:
    import counting

RULES = {
    "classify": "Mark row indices satisfying each predicate. Count the marks, respecting strict vs inclusive bounds. Check the complement.",
    "sets": "Deduplicate within each group. Separate shared and exclusive members. Reconcile the union before counting.",
    "round": "Keep remainders. Round at the stated level only. Check each ceiling against the two adjacent multiples.",
    "ratio": "Identify base and unit first. Distinguish point differences from relative change. Multiply back to check.",
    "balance": "Subtotal inflows and outflows separately. Reverse the net change to recover the start. Check any counts separately.",
    "units": "Convert to one unit. Track remainders and reconstruct the original quantity to check.",
    "locale": "Identify the decimal separator. Use integer minor units. Check digit groups and magnitude.",
    "stats": "Check count or weight totals. Sort for order statistics. Multiply the mean back by its denominator.",
    "product": "Split a factor by place value, sum partial products, then check by division when possible.",
    "division": "Keep quotient and remainder. Check divisor times quotient plus remainder equals dividend.",
    "sum": "Group terms into short subtotals. Estimate magnitude, then check by subtracting the subtotal.",
}
# First specific signal wins. Explicit operation takes priority over free text.
SIGNALS = {
    "locale": r"locale|separator|format indonesia|decimal comma|pemisah|koma desimal",
    "sets": r"kode yang berbeda|elemen berbeda|anggota unik|deduplikasi",
    "stats": r"weighted|mean|average|median|rata-rata|tertimbang",
    "round": r"ceil(?:ing)?|round(?:ing)?|dibulatkan|pembulatan|kotak|capacity",
    "ratio": r"ratio|rasio|persen\w*|percent\w*|proporsi|perubahan relatif",
    "division": r"divide|bagi|bagilah|pembagian|quotient",
    "classify": r"rank\w*|peringkat|menang|seri|wins?|draws?|ties|neither|eksklusif|di bawah|di atas|rentang|antara|scores? between",
    "units": r"convert|conversion|konversi|duration|durasi|detik|seconds|bytes|gib|kilogram",
    "balance": r"net|saldo|selisih|debit\w*|deletions|pengeluaran|stok|inventory",
    "product": r"multiply|product|kali|kalikan|perkalian",
}
PROFILES = {"gpt-5.6-luna": "compact", "gpt-6-luna": "audit"}


def requested(task):
    if type(task.get("without_tools", False)) is not bool:
        raise ValueError("Use a boolean without_tools")
    manual = task.get("without_tools", False) or bool(re.search(
        r"\b(?:tanpa (?:alat|kalkulator|tools?)|without (?:tools?|a calculator)|no tools)\b", task["task"], re.I)
        and (re.search(r"\b(?:hitung\w*|jumlah(?:kan)?|berapa|calculate|add|counts?|sum|average|divide|multiply|tally|how many)\b",
                       task["task"], re.I) or
             (counting.three_lists(task["task"]) and re.match(r"\s*(?:irisan|intersection)\b", task["task"], re.I))))
    if not manual and any(field in task for field in ("case_ids", "answer_width", "count_variant")):
        raise ValueError("Select without_tools for a manual counting contract")
    return manual


def operation(task):
    requested = task.get("math_method")
    if requested is not None:
        if requested not in RULES:
            raise ValueError("Unsupported arithmetic operation")
        return requested
    for name, pattern in SIGNALS.items():
        if name == "sets" and (counting.SET_WORDS.search(task["task"]) or counting.three_lists(task["task"])):
            return name
        if name == "classify" and counting.COUNT_WORDS.search(task["task"]):
            return name
        if re.search(r"\b(?:" + pattern + r")\b", task["task"], re.I):
            return name
    for symbol, name in (("%", "ratio"), ("/", "division"), ("÷", "division"),
                         ("×", "product"), ("*", "product"), ("-", "balance")):
        if re.search(r"\d\s*" + re.escape(symbol), task["task"]):
            return name
    return "sum"


def recheck(fields, review, revision):
    """Plan a single retry, preserving matching independent fields from the same revision."""
    if not isinstance(fields, list) or not 1 <= len(fields) <= 50:
        raise ValueError("Use an ordered list of named results")
    seen, affected = set(), []
    if review is not None:
        if type(review.get("attempt")) is not int or review["attempt"] not in (0, 1):
            raise ValueError("Invalid review attempt")
        if review.get("revision") != revision:
            return {"next": "checkpoint", "reason": "stale field checks"}
    statuses = {} if review is None else review["checks"]
    if not isinstance(statuses, dict):
        raise ValueError("Expected checks keyed by field ID")
    for item in fields:
        name, deps = item["name"], item.get("after", [])
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", name) or name in seen:
            raise ValueError("Invalid field ID")
        if type(deps) is not list or not set(deps) <= seen:
            raise ValueError("Require preceding field dependencies")
        seen.add(name)
        state = statuses.get(name, "unknown")
        if state not in ("match", "mismatch", "unknown"):
            raise ValueError("Invalid field comparison")
        if state != "match" or set(deps).intersection(affected):
            affected.append(name)
    if set(statuses) - seen:
        raise ValueError("Unexpected field")
    if not affected:
        return {"next": "await_review", "verification": "unverified", "fields": []}
    if review and review["attempt"] == 1:
        return {"next": "checkpoint", "reason": "unresolved after retry", "fields": affected}
    return {"fields": affected}


def guidance(method, profile):
    rule = RULES[method]
    if profile == "compact":
        return rule
    if profile != "audit":
        raise ValueError("Unknown arithmetic profile")
    return "Reset for each case. " + rule + " Recheck each field separately before output."


def draft(task, level, available):
    """Never turn a denied tool, missing approval or sensitive task into a new execution route."""
    if task.get("effect") != "read" or task.get("denied", False) is not False:
        return dict(next="stop_denied")
    if (task.get("conflict") or task.get("ambiguous") or task.get("missing_inputs")
            or task.get("unclear_key") or task.get("unclear_bounds") or task.get("unclear_nulls")):
        return dict(next="clarify")
    if task.get("zero_denominator") or task.get("unclear_units") or task.get("unknown_base"):
        return dict(next="clarify")
    if re.search(r"(?:[/÷]|\b(?:divided by|dibagi)\b)\s*[+-]?0+(?:[.,]0+)?(?![\d.,])", task["task"], re.I):
        return dict(next="clarify", reason="zero denominator")
    if not task.get("locale") and re.search(r"(?<![\d.,])\d{1,3}[.,]\d{3}(?![\d.,])", task["task"]):
        return dict(next="clarify", reason="confirm decimal or thousands separator")
    if level in ("deep", "critical") or task.get("requires_verified"):
        return dict(next="checkpoint", reason="independent evidence required")
    rows = task.get("rows", 1)
    if type(rows) is not int or rows < 1:
        raise ValueError("Use a positive row count")
    method = operation(task)
    variant = task.get("count_variant")
    overlap = method == "sets" and (variant == "overlap" or (variant is None and counting.three_lists(task["task"])))
    if overlap and counting.ambiguous_pair(task["task"]):
        return dict(next="clarify", reason="exactly two lists or at least two lists?")
    literal = not counting.NON_LITERAL.search(task["task"])
    if not literal and variant in ("membership", "overlap"):
        return dict(next="clarify", reason="literal key rules conflict with requested normalization")
    profile = task.get("math_profile", "compact")
    legacy = profile == "experiment"
    typed = "case_ids" in task or "answer_width" in task or profile == "checked"
    free = not typed and not any(k in task for k in ("count_variant", "result_fields", "field_review"))
    # Avoid a forced schema on high effort. Keep explicit contracts and field repairs.
    if (free and "math_profile" not in task and task.get("model") == "gpt-6-luna"
            and task.get("effort") == "high"):
        profile = "plain"
    if typed:
        if ("case_ids" not in task or "answer_width" not in task or
                "result_fields" in task or "field_review" in task or
                task.get("math_profile", "checked") != "checked"):
            raise ValueError("Specify case_ids and answer_width separately from field retries and other profiles")
        contract = counting.schema(task["case_ids"], task["answer_width"])
        if task.get("count_variant") in ("membership", "bands"):
            if task["answer_width"] != 3:
                raise ValueError("These checks require triples")
            if len(task["case_ids"]) != 1:
                return dict(next="checkpoint", reason="split into individual cases", batch_size=1)
        profile = "checked"
    elif legacy:
        profile = PROFILES.get(task.get("model"), "compact")
    size = 3 if method in ("sets", "classify", "stats") or profile == "audit" else 5
    # A case spans all three lists. Never split rows or start additional requests automatically.
    single_case = (overlap and literal and free and profile == "plain" and
                   task.get("model") == "gpt-6-luna" and task.get("effort") == "high" and 36 <= rows <= 48)
    if rows > 12 * size and overlap and not single_case:
        return dict(next="checkpoint", reason="keep each key together across all three lists when splitting",
                    batch_unit="case", batch_size=1)
    if rows > 12 * size and not single_case:
        return dict(next="checkpoint", reason="split inputs before calculating", batch_size=size)
    targets = {}
    schema_size = 0
    if free and profile == "plain":
        text = counting.HIGH_THREE if overlap and literal else counting.HIGH_CHECK
    elif typed:
        text = counting.instructions(task["task"], method, RULES[method], "overlap" if overlap else variant)
        targets["response_schema"] = contract
        schema_size = len(json.dumps(contract).encode())
    elif not legacy and profile == "compact" and method in ("classify", "sets"):
        selected = counting.select(task["task"], method, variant)
        text = counting.HIGH_THREE if overlap else counting.RULES[selected]
    else:
        if "count_variant" in task:
            raise ValueError("Counting variants require a counting method and compact or checked profile")
        text = guidance(method, profile)
    if method == "sets" and not literal and not legacy:
        text = ("Use the requested normalization before marking membership once per key and list. "
                "Preserve the requested output order.") + (" " + counting.FORMAT if typed else "")
    if "result_fields" in task or "field_review" in task:
        targets = recheck(task["result_fields"], task.get("field_review"), task["revision"])
        if "next" in targets:
            return targets
        text += " Calculate only these fields in order: " + ", ".join(targets["fields"]) + "."
    if not typed and profile != "plain":
        text += " Keep assumptions separate. If checks disagree, retry only affected fields once. Flag uncertainty."
    units = (len(text.encode()) + schema_size + 2) // 3
    if units > available:
        return dict(next="checkpoint", reason="preserve verification reserve")
    if single_case:
        targets["batch_unit"] = "case"
    return dict(next="draft", math_method=method, profile=profile, batch_size=1 if single_case else min(rows, size),
                verification="unverified", instructions=text, estimated_units=units,
                remaining_before_reserve=available - units, **targets)
