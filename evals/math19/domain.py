"""One matched calculation per skill. Public arithmetic probes, separate from the 504-case suite."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.math19 import collect, score
from evals.field19 import run
from evals.field19.score import require
from scripts import sync, tool_policy

# Question text only goes to the runner. Answer expressions stay in the scorer.
TASKS = {
    "deep-research-council": ("Of 80 responses 32 agreed and 8 were blank. Return valid votes, valid disagreements and agreement percent of all.", [80-8,80-8-32,32*100//80]),
    "academic-writing": ("Sample of 180 loses 12 then 8 people. Split the remainder equally into 4 arms. Return lost, retained, per arm.", [12+8,180-12-8,160//4]),
    "platform-migration": ("70 accounts moved to web, 46 to mobile, 13 to both. Return web only, mobile only, unique moved.", [70-13,46-13,70+46-13]),
    "document-intelligence": ("Invoice: 7 units at 25 and 5 at 14, then discount 15. Return line one, line two, invoice due.", [7*25,5*14,7*25+5*14-15]),
    "natural-writing": ("Draft of 840 words. Cut 120 and add 35. Return final length, net words removed, gap below 800.", [840-120+35,120-35,800-755]),
    "technical-docs-and-adr": ("Three doc examples each return 12 records and two return 7 each. Return example count, records total and largest example.", [3+2,3*12+2*7,12]),
    "product-discovery-and-specs": ("Conversion goes from 20% to 25% for 400 visits in each period. Return old conversions, new conversions, relative increase percent.", [400//5,400//4,5*100//20]),
    "ai-video-production": ("Clips of 2, 4 and 6 seconds at 24 fps, with two 12-frame overlaps. Return raw frames, removed frames, final seconds.", [12*24,2*12,(288-24)//24]),
    "research-data-analysis": ("Values 10, 20 and missing have weights 3, 2 and 4. Drop missing. Return valid weight, weighted sum and weighted mean.", [3+2,10*3+20*2,70//5]),
    "database-and-storage": ("Table A keys 1,1,2; B keys 1,1,1,3. Return inner join rows, unique matched keys, unmatched A rows.", [2*3,1,1]),
    "business-intelligence": ("Shop A sold to 8/20 visitors and B to 12/60. Return total buyers, visitors, pooled conversion percent.", [8+12,20+60,20*100//80]),
    "performance-and-cost-engineering": ("3 instances at 12 cents per hour for 8 hours, then 2 for 4 more hours. Return instance hours and costs for the first and second intervals in cents.", [3*8+2*4,3*8*12,2*4*12]),
    "web-ui-design": ("Viewport 1200px, margins 60px per side, four equal columns and three 24px gaps. Return inner width, total gap, column width.", [1200-120,3*24,(1080-72)//4]),
    "ui-component-motion": ("Animation starts after 120ms, runs three times for 180ms each with 50ms between runs. Return active time, total gaps, end time in ms.", [3*180,2*50,120+540+100]),
    "accessibility-engineering": ("Of 48 keyboard checks, 5 fail and 3 are skipped. Return passed, attempted, tests that still need attention.", [48-5-3,48-3,5+3]),
    "localization-engineering": ("Prices 1.234,50 and 2.000,05 use Indonesian notation. Return both amounts followed by their sum in minor units, 100 per major unit.", [123450,200005,123450+200005]),
    "software-testing": ("200 tests, 25 skipped and 7 failed. Return executed, passed and failure percent among executed.", [200-25,175-7,7*100//175]),
    "android-compose": ("Density 3 pixels per dp. Return pixel width, height and area for a 16dp by 8dp box.", [16*3,8*3,48*24]),
    "ios-development": ("A 72 by 48 pixel icon at scale 3. Return width and height in points and area in square points.", [72//3,48//3,24*16]),
    "desktop-development": ("Logical width 960 at 125% and then 150% scale. Return both physical widths and the pixel increase.", [960*5//4,960*3//2,240]),
    "api-backend-architecture": ("IDs by page: [1,2,3], [3,4,5], [5,6]. Return total entries, unique IDs and extra occurrences.", [3+3+2,6,8-6]),
    "mcp-server-development": ("Requests A,B,C,D,E. Responses A,C,C,E. Return distinct matched IDs, unanswered requests, extra responses.", [3,5-3,4-3]),
    "project-scaffolding": ("64 files, 14 generated and 8 vendor files, with 3 in both groups. Return unique excluded, kept, generated only.", [14+8-3,64-19,14-3]),
    "agent-evaluation-observability": ("Out of 50 paired cases 30 pass both, 8 only baseline, 10 only candidate. Return baseline passes, candidate passes, both fail.", [30+8,30+10,50-30-8-10]),
    "debugging-and-observability": ("Spans [0,80] and [45,100] ms. Return summed durations, overlap and union duration.", [80+100-45,80-45,100]),
    "incident-response-and-forensics": ("Alert at 09:15 UTC+7, review at 03:05 UTC same day. Return UTC alert hour, minute and delay in minutes.", [9-7,15,60-15+5]),
    "ai-llm-engineering": ("Input 1200 tokens includes 300 cached. Output 200. Return uncached input, total tokens including cache, combined uncached plus output.", [1200-300,1200+200,900+200]),
    "token-efficiency": ("Estimate each of 31, 11 and 16 bytes as ceil(bytes/3) tokens. Return sum of estimates, largest estimate and estimate if concatenated first.", [11+4+6,11,(31+11+16+2)//3]),
    "usage-limit-recovery": ("Quota 500 calls, used 325, reserve 25 of the remaining calls. Return unused, available excluding reserve, used percent.", [500-325,175-25,325*100//500]),
    "skill-development-and-evaluation": ("Initial passes 84/100. Fix 9 failures but break 4 passes. Return new passes, net gain and new failures total.", [84+9-4,9-4,100-89]),
    "release-engineering": ("Files with additions/deletions [8,3], [1,4], [2,2]. Return churn, net added lines, count of shrinking files.", [8+3+1+4+2+2,8-3+1-4+2-2,1]),
    "skill-security-audit": ("Findings IDs A,A,B,C,D,D,D in one scope. Return total, distinct and extra occurrences.", [7,4,7-4]),
    "application-security": ("Access review counts: 14 identity gaps, 9 logging gaps, 4 in both. Return identity only, logging only, unique gaps.", [14-4,9-4,14+9-4]),
    "infrastructure-iac": ("Peak demand 730 units/min, steady 380. One node serves 100/min. Return peak nodes, steady nodes and additional nodes for peak.", [(730+99)//100,(380+99)//100,8-4]),
    "codebase-memory": ("Of 85 notes 10 are stale. Of the rest, 7 are duplicates. Return current before deduplication, current unique, total removed.", [85-10,75-7,10+7]),
    "hermes-agent": ("Profile A used 3 sessions of 40 units, profile B used 4 of 25. Return A, B, combined usage.", [3*40,4*25,120+100]),
    "mcp-workspace": ("Eight write attempts include 2 retries of already confirmed writes and 1 separate unconfirmed action. All others confirmed once. Return unique actions, unique confirmed, unresolved.", [8-2,8-2-1,1]),
}


def cases():
    require(sync.SKILLS.keys() == TASKS.keys())
    names = sorted(TASKS)
    for i in range(5):
        group = names[i::5]
        for guided in (bool(i % 2), not bool(i % 2)):
            yield str(i) + ("-guide" if guided else "-base"), dict(
                instruction="For each skill ID, answer its numerical question.",
                items=[dict(id=k, data=TASKS[k][0]) for k in group]), guided


def prompt(group, guided, model):
    items = [dict(id=x["id"], data=tool_policy.guide(x["id"], legacy=True) + " " + x["data"])
             for x in group["items"]] if guided else group["items"]
    return run.prompt(group, items, False)


def replay(folder):
    runs = []
    for model in collect.MODELS:
        skill = {k:{} for k in TASKS}
        tokens = {"base":0, "guide":0}
        invalid = {"base":[], "guide":[]}
        for key, group, guided in cases():
            row = score.read(folder / model / (key+".json"))
            require(row["model"] == model and row["prompt_sha256"] == run.digest(prompt(group,guided,model)))
            require(row["status"] in {"invalid", "ok"})
            mode = "guide" if guided else "base"
            if row["status"] == "invalid":
                invalid[mode].extend(x["id"] for x in group["items"])
            tokens[mode] += row["usage"]["input_tokens"] + row["usage"]["output_tokens"]
            require(set(row["answers"]) == ({x["id"] for x in group["items"]} if row["status"] == "ok" else set()))
            for x in group["items"]:
                k = x["id"]
                skill[k][mode] = sum(score.classify(TASKS[k][1],row["answers"].get(k))[0])
        runs.append(dict(model=model, skills=skill, tokens=tokens, invalid=invalid, correct={
            m:sum(item[m]==3 for item in skill.values()) for m in tokens}))
    return runs


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", choices=collect.MODELS)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    if args.model:
        collect.collect(args.model, args.out, 1, cases=cases, build_prompt=prompt)
    else:
        source = replay(args.out)
        for r in source:
            print(r["model"], r["correct"])
        target = HERE / "domain.json"
        if args.write:
            target.write_bytes((json.dumps(source, indent=2)+"\n").encode())
        require(score.read(target) == source)
