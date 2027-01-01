"""Choose the least costly suitable authorized route; do not grant permissions or run commands."""
import re

if __package__:
    from . import mental_math
else:
    import mental_math

GROUPS = {
    "source": "deep-research-council academic-writing platform-migration",
    "document": "document-intelligence natural-writing technical-docs-and-adr product-discovery-and-specs ai-video-production",
    "query": "research-data-analysis database-and-storage business-intelligence performance-and-cost-engineering",
    "ui": "web-ui-design ui-component-motion accessibility-engineering localization-engineering",
    "test": "software-testing android-compose ios-development desktop-development api-backend-architecture "
            "mcp-server-development project-scaffolding",
    "trace": "agent-evaluation-observability debugging-and-observability incident-response-and-forensics "
             "ai-llm-engineering token-efficiency usage-limit-recovery skill-development-and-evaluation",
    "artifact": "release-engineering skill-security-audit application-security infrastructure-iac "
                "codebase-memory hermes-agent",
    "connector": "mcp-workspace",
}
OWNERS = {name: group for group, members in GROUPS.items() for name in members.split()}
LABEL = {
    "source": "primary sources", "document": "the source document", "query": "read-only queries",
    "ui": "the rendered interface", "test": "a focused test", "trace": "recorded traces",
    "artifact": "local artifacts", "connector": "a scoped connector",
}
METHODS = {
    "source": ("source", "web"), "document": ("document", "file"), "query": ("sqlite", "python", "query"),
    "ui": ("browser", "device", "screen"), "test": ("test", "device"),
    "trace": ("trace", "file"), "artifact": ("artifact", "file"), "connector": ("structured", "browser", "screen"),
    "scalar": ("decimal", "calculator", "python"), "aggregate": ("sqlite", "decimal", "python"),
}
COMPUTE = {
    "scalar": "Use exact inputs and units. Check the denominator, recompute independently and round once at the end.",
    "aggregate": "Set the row grain and exclusions first. Check duplicates, empty sets and units. Recompute by a separate method.",
}
NUMERIC = re.compile(r"\b(?:calculate|compute|sum|average|percentage|percentile|mean of|hitung(?:lah)?|jumlahkan|persentase|rata-rata)\b", re.I)
TABULAR = re.compile(r"\b(?:rows?|tables?|group(?:ed)?|records?|dataset|csv|tabel|baris|kelompok|rekaman)\b", re.I)


NUMERICAL_CHECKS = {
    "deep-research-council": "Match denominators across sources.",
    "academic-writing": "Reconcile sample sizes per table.",
    "platform-migration": "Count overlaps once per phase.",
    "document-intelligence": "Match line totals to invoice totals.",
    "natural-writing": "Preserve quantities and units.",
    "technical-docs-and-adr": "Recheck example outputs.",
    "product-discovery-and-specs": "State the baseline and target window.",
    "ai-video-production": "Check frame rate and cut lengths.",
    "research-data-analysis": "Recheck weights and missing rows.",
    "database-and-storage": "Check join multiplicity by key.",
    "business-intelligence": "Pool counts before dividing.",
    "performance-and-cost-engineering": "Match billing units and intervals.",
    "web-ui-design": "Fit gaps and widths to the viewport.",
    "ui-component-motion": "Include delay in total duration.",
    "accessibility-engineering": "Check contrast before rounding.",
    "localization-engineering": "Confirm decimal and group marks.",
    "software-testing": "Separate skips from passes.",
    "android-compose": "Check density before converting dp.",
    "ios-development": "Distinguish points from pixels.",
    "desktop-development": "Recheck scale per display.",
    "api-backend-architecture": "Count unique IDs across pages.",
    "mcp-server-development": "Pair request and response IDs.",
    "project-scaffolding": "Exclude generated files from counts.",
    "agent-evaluation-observability": "Pair scores by case ID.",
    "debugging-and-observability": "Check overlapping span times.",
    "incident-response-and-forensics": "Normalize times to UTC first.",
    "ai-llm-engineering": "Separate cached and billed tokens.",
    "token-efficiency": "Label estimates and rounding level.",
    "usage-limit-recovery": "Check reset zone and remaining quota.",
    "skill-development-and-evaluation": "Separate gains and regressions.",
    "release-engineering": "Reconcile changes per file.",
    "skill-security-audit": "Count distinct findings per scope.",
    "application-security": "Group findings by affected control.",
    "infrastructure-iac": "Check peak and steady capacity.",
    "codebase-memory": "Count only current revisions.",
    "hermes-agent": "Separate usage per active profile.",
    "mcp-workspace": "Count confirmed actions once.",
}


def guide(skill, *, legacy=False):
    check = "Without tools, recheck each figure." if legacy else "No tools? Check bounds, IDs, order."
    return f"Prefer {LABEL[OWNERS[skill]]}. {NUMERICAL_CHECKS[skill]} {check}"


def math_reference():
    return ("# Arithmetic without tools\n\n"
            "Apply only the relevant rule. Confirm inputs, units, period and denominator. Ask when a missing "
            "base or ambiguous separator changes the result. Keep estimates separate from measured facts. "
            "Never assume that missing values are zero. Clarify ambiguous keys, boundaries and null handling. "
            "For high-effort GPT-6, keep the request short and avoid forcing JSON unless requested.\n\n"
            "## Three lists\n\n" + mental_math.counting.HIGH_THREE +
            " Follow an explicit normalization policy instead if supplied. Ask if 'in two' is ambiguous. "
            "A pairwise intersection includes triple matches unless excluded. Check that exactly two plus "
            "all three equals at least two. Consider one case per request for longer lists when the budget allows. "
            "Keep each key together across all lists when splitting long inputs. "
            "Use this guidance only for membership counts. For sums or joins preserve row multiplicity.\n\n"
            "## Other calculations\n\n" + mental_math.counting.HIGH_CHECK + "\n\n" +
            "\n".join(f"- **{key}** {rule}" for key, rule in
                      (mental_math.RULES | mental_math.counting.RULES).items()) +
            "\n\nUse bands and membership only for those exact definitions. Work on one case at a time. "
            "Follow the requested format. Apply the following only to fixed-width JSON answers. " +
            mental_math.counting.FORMAT +
            " Formatting cannot establish numerical correctness. Never fabricate a zero for unknown data."
            "\n\nGroup long lists by stable IDs. Verify each requested field, preserving order. "
            "Recheck only inconsistent fields and any dependent totals. If checks still disagree, report "
            "uncertainty. A self-check is not independent verification. For critical decisions require "
            "external evidence. Do not bypass a denied operation.\n")


def focus(skill, kind, method):
    """Small calculation-only request; the full guide remains the fallback for other work."""
    if kind not in COMPUTE or (method != "draft" and method not in METHODS[kind]):
        raise ValueError("Unknown calculation method")
    if method == "draft":
        instruction = ("Work one case at a time. Use a separate subtotal for each requested field. "
                       "Check an independent identity before returning the fields in order.")
    elif method == "sqlite":
        instruction = ("Use one read-only SQLite query. Keep each referenced column in scope. "
                       "Check join multiplicity, null handling and integer division. Return columns in requested order.")
    else:
        instruction = "Use exact decimal or rational arithmetic. Preserve precision through intermediate steps."
    return f"{skill}. {COMPUTE[kind]} {instruction}"


def requirement(task, skills):
    explicit = task.get("calculation")
    if explicit is not None:
        if explicit not in COMPUTE:
            raise ValueError("Unsupported calculation type")
        return explicit
    text = task["task"]
    if NUMERIC.search(text) and task["effect"] == "read":
        return "aggregate" if TABULAR.search(text) else "scalar"
    groups = {OWNERS[name] for name in skills}
    return next(iter(groups)) if len(groups) == 1 else None


def restrict(task, skills):
    """Unlabelled legacy routes continue through the ordinary planner for non-numeric tasks."""
    if any(skill not in OWNERS for skill in skills):
        raise ValueError("Unknown skill")
    kind = requirement(task, skills)
    routes = task.get("routes", [])
    strict = kind in COMPUTE or any("capability" in route for route in routes)
    if not strict:
        return task, kind
    if kind is None:
        return dict(task, ambiguous=True), kind
    if len({route["name"] for route in routes}) != len(routes):
        raise ValueError("Duplicate host route")
    candidates = []
    for route in routes:
        capability = route.get("capability", route.get("name"))
        if capability not in METHODS[kind]:
            continue
        if kind in COMPUTE and (task["effect"] != "read" or route.get("effect") != "read"):
            continue
        candidates.append(dict(route, capability=capability))
    return dict(task, routes=candidates), kind
