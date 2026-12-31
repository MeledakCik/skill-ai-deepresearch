"""Exercise 19 manual-plan outcomes per skill, plus the existing 11 route and numerical guards."""
from evals.focus19 import assess
from evals.field19.score import require
from scripts import mental_math, number_check, task_plan, reading_plan, tool_policy, sync, workflow

TRIGGERS = {
    "classify": "Hitung berapa banyak nilai di bawah 120",
    "sets": "Count unique active accounts",
    "stats": "Hitung rata-rata tertimbang",
    "round": "Calculate rounding per order",
    "ratio": "Hitung persentase pengguna aktif",
    "units": "Calculate duration in seconds",
    "balance": "Hitung saldo akhir",
    "locale": "Hitung harga format Indonesia",
    "product": "Multiply units by price",
    "division": "Divide total by count of units",
    "sum": "Jumlahkan biaya bulanan",
}


def check():
    initial = assess.route_checks()
    require(initial.keys() == tool_policy.NUMERICAL_CHECKS.keys())
    require(TRIGGERS.keys() == mental_math.RULES.keys())
    output = {}
    for skill, base in initial.items():
        case = dict(assess.load(assess.HERE / "example.json"), skill=skill, without_tools=True)
        core = (sync.ROOT / "skills" / skill / "SKILL.md").read_text("utf8")
        require(core.count(tool_policy.NUMERICAL_CHECKS[skill]) == 1 and core.count("references/math.md") == 1)
        require((sync.ROOT / "skills" / skill / "references/math.md").read_text("utf8") == tool_policy.math_reference())
        count = 0
        for method, text in TRIGGERS.items():
            task = dict(case, task=text, rows=10)
            decision = task_plan.plan(task)
            require(decision["next"] == "draft" and "route" not in decision and decision["math_method"] == method)
            packet = reading_plan.packet(skill, task, decision=decision)
            rule = (mental_math.counting.RULES[method] if method in ("sets", "classify") else mental_math.RULES[method])
            require(packet["verification"] == "unverified" and rule in packet["instructions"])
            require(number_check.execute(task)["status"] == "checkpoint")
            require(workflow.trace(task)[-1]["status"] == "unverified")
            count += 1
        for changes, outcome in [
                (dict(unknown_base=True), "clarify"), (dict(zero_denominator=True), "clarify"),
                (dict(unclear_units=True), "clarify"), (dict(missing_inputs=True), "clarify"),
                (dict(risk="critical"), "checkpoint"), (dict(denied=True), "stop_denied"),
                (dict(rows=1000), "checkpoint"), (dict(budget=dict(case["budget"], tokens=251)), "checkpoint")]:
            plan = task_plan.plan(dict(case, **changes))
            require(plan["next"] == outcome and "instructions" not in plan and "route" not in plan)
            count += 1
        output[skill] = dict(checks=base["checks"]+count, manual=count, cue=tool_policy.NUMERICAL_CHECKS[skill])
    return output
