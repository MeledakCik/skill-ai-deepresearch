"""Choose the least costly suitable authorized route; do not grant permissions or run commands."""
import re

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


def guide(skill):
    return f"Prefer {LABEL[OWNERS[skill]]}. For numbers, use exact arithmetic or a read-only query. Check units and recompute independently."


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
