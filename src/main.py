import argparse
import json
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
from typing import TypedDict
from uuid import uuid4

from langgraph.graph import END, START, StateGraph

from .inputs import FIELDS, read
from .pricing import FINISH, MATERIALS, Line, price
from .render import render


class State(TypedDict):
    intent: str
    paths: list[Path]
    mode: str
    docs: list[dict]
    report: dict
    out: Path
    revision: int
    quote_id: str


def extract(s):
    if s.get("docs"):
        return {"docs": s["docs"]}
    return {"docs": [read(p, s["mode"]) for p in sorted(set(s["paths"]))]}


def issue(code, owner, action, scope="RFQ", effect="BLOCK_RELEASE"):
    return {
        "code": code,
        "owner": owner,
        "next_action": action,
        "scope": scope,
        "effect": effect,
        "status": "PENDING",
    }


def reconcile(s):
    docs = s["docs"]
    rfqs = {d["rfq"] for d in docs if d["rfq"]}
    customers = {d["customer"] for d in docs if d["customer"]}
    if len(rfqs) > 1 or len(customers) > 1:
        raise ValueError("Mixed RFQs or customers")
    groups = defaultdict(list)
    numbered = {}
    issues = []
    if not rfqs or not customers:
        issues.append(
            issue(
                "MISSING_IDENTITY",
                "Estimator",
                "Confirm RFQ ID and customer before release",
            )
        )
    requests = {}
    for doc in docs:
        for key in ("discount_percent", "delivery_request"):
            value = doc["requests"].get(key)
            if value is not None:
                if (
                    key in requests
                    and value != requests[key]
                    and not doc.get("supplement")
                ):
                    raise ValueError("Conflicting commercial requests; please clarify")
                requests[key] = value
        for original in doc["rows"]:
            row = dict(original, supplement=True) if doc.get("supplement") else original
            part = row["facts"]["part"]
            if (
                row["line"] is not None
                and numbered.setdefault(row["line"], part) != part
            ):
                raise ValueError("Conflicting part identifiers")
            groups[part].append(row)
        for note in doc["notes"]:
            if note.startswith("Notes:"):
                issues.append(
                    issue(
                        "ENGINEERING_REVIEW",
                        "Engineering",
                        note,
                        doc["rows"][0]["facts"]["part"]
                        if len({row["facts"]["part"] for row in doc["rows"]}) == 1
                        else "RFQ",
                    )
                )
    if (
        any(n.startswith("Lines 4-5") for d in docs for n in d["notes"])
        and not {4, 5} <= numbered.keys()
    ):
        issues.append(
            issue("INCOMPLETE_SET", "Estimator", "Obtain referenced lines 4-5")
        )
    lines = []
    for part, rows in groups.items():
        numbers = {r["line"] for r in rows if r["line"] is not None}
        if len(numbers) > 1:
            raise ValueError("Distinct lots require estimator review")
        facts = {}
        holds = []

        def hold(code, action, owner="Customer", *, holds=holds, part=part):
            holds.append(action)
            issues.append(issue(code, owner, action, part, "BLOCK_PRICING"))

        revisions = sorted({r["revision"] for r in rows if r.get("revision")})
        if len(revisions) > 1:
            hold(
                "REVISION_CONFLICT",
                "Confirm drawing revision: " + " or ".join(revisions),
                "Engineering",
            )

        for key in FIELDS:
            confirmed = [
                row["facts"][key]
                for row in rows
                if row.get("supplement") and key in row["facts"]
            ]
            if confirmed:
                facts[key] = confirmed[-1]
                continue
            values = {row["facts"][key] for row in rows if key in row["facts"]}
            if len(values) > 1:
                choices = " or ".join(
                    f"{v:,}" if isinstance(v, D) else v for v in sorted(values)
                )
                hold("SPEC_CONFLICT", f"Confirm {key}: {choices}")
            elif not values:
                hold(
                    "MISSING_" + key.upper(),
                    f"Confirm {key}",
                    "Estimator" if key == "cycle" else "Customer",
                )
            else:
                facts[key] = values.pop()
        for key in ("tol", "qty", "cycle", "mass"):
            val = facts.get(key)
            if val is not None and (val <= 0 or (key == "qty" and val != int(val))):
                hold("INVALID_SPEC", f"Correct {key}")
        if "material" in facts and facts["material"] not in MATERIALS:
            hold("NO_MATERIAL_RATE", "Material requires a custom quote", "Procurement")
        if D(0) < facts.get("tol", 0) < D(".02"):
            hold(
                "NO_MACHINE_RATE",
                "Tolerance requires engineering review",
                "Engineering",
            )
        if "finish" in facts and facts["finish"] not in FINISH:
            hold("UNKNOWN_FINISH", "Review finish", "Engineering")
        lines.append(
            {
                "number": next(iter(numbers), 0),
                "part": part,
                "facts": facts,
                "evidence": rows,
                "holds": holds,
                "price": None,
            }
        )
    requests["parts"] = list(groups)
    quote_id = s.get("quote_id") or "Q-" + uuid4().hex[:8].upper()
    revision = s.get("revision", 1)
    return {
        "report": {
            "quote": f"{quote_id}-R{revision}",
            "policy": "v1",
            "rfq": next(iter(rfqs), "RFQ pending"),
            "intent": s.get("intent", "CREATE_QUOTE"),
            "manifest": [
                {k: d[k] for k in ("name", "kind", "status")}
                for d in docs
                if "name" in d
            ],
            "customer": next(iter(customers), "To be confirmed"),
            "mode": s["mode"],
            "requests": requests,
            "usage": [u for d in docs for u in d["usage"]],
            "issues": issues,
            "lines": sorted(lines, key=lambda l: l["number"]),
        }
    }


def calculate(s):
    r = s["report"]
    for line in r["lines"]:
        if not line["holds"]:
            line["price"] = price(Line(**line["facts"]))
    return {"report": r}


def review(s):
    r = s["report"]
    totals = [l["price"]["total"] for l in r["lines"] if l["price"]]
    r["subtotal"] = sum(totals) if totals else None
    if totals and sum(totals) >= 50000:
        r["issues"].append(
            issue("LARGE_QUOTE", "Sales manager", "Approve priced scope and amount")
        )
    req = r["requests"]
    if req.get("discount_percent"):
        r["issues"].append(
            issue(
                "DISCOUNT_EXCEPTION",
                "Sales manager",
                f"Review separate {req['discount_percent']}% request; not applied",
            )
        )
    if req.get("delivery_request"):
        r["issues"].append(
            issue(
                "DELIVERY_UNCONFIRMED", "Production planning", req["delivery_request"]
            )
        )
    r["approval"] = (
        "PENDING"
        if any(i["owner"] == "Sales manager" for i in r["issues"])
        else "NOT_TRIGGERED"
    )
    r["release"] = "DRAFT ONLY"
    return {"report": r}


def write(s):
    render(s["report"], s["out"])
    return {"report": s["report"]}


graph = StateGraph(State)
for name, fn in [
    ("extract", extract),
    ("reconcile", reconcile),
    ("price", calculate),
    ("review", review),
    ("render", write),
]:
    graph.add_node(name, fn)
graph.add_edge(START, "extract")
graph.add_edge("extract", "reconcile")
graph.add_conditional_edges(
    "reconcile",
    lambda s: (
        "review"
        if s.get("intent") == "REVIEW_RFQ"
        else "price"
        if any(not l["holds"] for l in s["report"]["lines"])
        else "review"
    ),
    ["price", "review"],
)
graph.add_edge("price", "review")
graph.add_conditional_edges(
    "review",
    lambda s: END if s.get("intent") == "REVIEW_RFQ" else "render",
    [END, "render"],
)
graph.add_edge("render", END)
app = graph.compile()


def run(paths, mode, out):
    if mode not in ("offline", "bedrock", "qwen"):
        raise ValueError("Unknown execution mode")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Choose an empty output directory for this revision")
    try:
        return app.invoke({"paths": paths, "mode": mode, "out": out})["report"]
    except Exception as exc:
        (out / "review.json").write_text(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "owner": "Operator",
                    "error": type(exc).__name__,
                    "action": "Check inputs and dependencies; rerun in a fresh directory.",
                }
            ),
            encoding="utf8",
        )
        raise


if __name__ == "__main__":
    from .env import load_dotenv

    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", required=True, choices=["offline", "bedrock", "qwen"])
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    folder = Path("outputs") / (args.mode + "-" + uuid4().hex[:8])
    result = run(args.files or list(Path("samples").glob("*.*")), args.mode, folder)
    print(args.mode, folder, "Model calls:", len(result["usage"]))
    for item in result["lines"]:
        print(
            item["part"],
            item["price"]["total"]
            if item["price"]
            else "HOLD: " + "; ".join(item["holds"]),
        )
    print(
        "Priced subtotal (MYR):", result["subtotal"], "| Approval:", result["approval"]
    )
