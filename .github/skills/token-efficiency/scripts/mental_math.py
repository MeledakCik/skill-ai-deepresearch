"""Bounded arithmetic instructions for hosts with an explicit no-tools request."""
import re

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
    "sets": r"distinct|unique|intersection|union|duplicates?|unik|duplikat|irisan|himpunan",
    "stats": r"weighted|mean|average|median|rata-rata|tertimbang",
    "round": r"ceil(?:ing)?|round(?:ing)?|dibulatkan|pembulatan|kotak|capacity",
    "ratio": r"ratio|rasio|persen\w*|percent\w*|proporsi|perubahan relatif",
    "division": r"divide|bagi|bagilah|pembagian|quotient",
    "classify": r"count|below|above|rank\w*|lebih dari|kurang dari|berapa banyak|peringkat|frekuensi",
    "units": r"convert|conversion|konversi|duration|durasi|detik|seconds|bytes|gib|kilogram",
    "balance": r"net|saldo|selisih|debit\w*|deletions|pengeluaran|stok|inventory",
    "product": r"multiply|product|kali|kalikan|perkalian",
}
PROFILES = {"gpt-5.6-luna": "compact", "gpt-6-luna": "audit"}


def requested(task):
    if type(task.get("without_tools", False)) is not bool:
        raise ValueError("Use a boolean without_tools")
    return task.get("without_tools", False) or bool(re.search(
        r"\b(?:tanpa (?:alat|kalkulator)|without (?:tools|a calculator)|no tools)\b", task["task"], re.I)
        and re.search(r"\b(?:hitung\w*|jumlahkan|calculate|add|count|sum|average|divide|multiply)\b",
                      task["task"], re.I))


def operation(task):
    requested = task.get("math_method")
    if requested is not None:
        if requested not in RULES:
            raise ValueError("Unsupported arithmetic operation")
        return requested
    for name, pattern in SIGNALS.items():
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
    if task.get("conflict") or task.get("ambiguous") or task.get("missing_inputs"):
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
    profile = task.get("math_profile", "compact")
    if profile == "experiment":
        profile = PROFILES.get(task.get("model"), "compact")
    size = 3 if method in ("sets", "classify", "stats") or profile == "audit" else 5
    if rows > 12 * size:
        return dict(next="checkpoint", reason="split inputs before calculating", batch_size=size)
    text = guidance(method, profile)
    targets = {}
    if "result_fields" in task or "field_review" in task:
        targets = recheck(task["result_fields"], task.get("field_review"), task["revision"])
        if "next" in targets:
            return targets
        text += " Calculate only these fields in order: " + ", ".join(targets["fields"]) + "."
    text += " Keep assumptions separate. If checks disagree, retry only affected fields once. Flag uncertainty."
    units = (len(text.encode()) + 2) // 3
    if units > available:
        return dict(next="checkpoint", reason="preserve verification reserve")
    return dict(next="draft", math_method=method, profile=profile, batch_size=min(rows, size),
                verification="unverified", instructions=text, estimated_units=units,
                remaining_before_reserve=available - units, **targets)
