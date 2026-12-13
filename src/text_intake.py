"""Evidence-preserving text intake. Only the operator may supply intent."""

import re
from decimal import Decimal

from . import llm
from .inputs import FIELDS, normalize

_ID = r"(?<![A-Z0-9_-])(?!RFQ-)\b([A-Z][A-Z0-9]*-\d+[A-Z0-9-]*)(?![A-Z0-9_-])"
_LABEL = r"(?:\bpart\s*(?:number|no\.?|#)|料号|零件号)\s*[:：#]?\s*([\w-]+)"
_COUNT = r"(?<![\w.+-])(?:\d{1,3}(?:,\d{3})+|\d+)(?!\w|[.,]\d)"
_NUM = r"(?<![\w.+-])\d+(?:\.\d+)?"
_UNITS = {"mass": r"kg", "cycle": r"min(?:ute)?s?", "tol": r"mm"}


def classify(text: str) -> str:
    t = text.lower().strip()
    actions = re.sub(
        r"(?:do not|don't|never) (?:send|approve|email)|(?:不要|禁止|不得)(?:发送|批准|审批)",
        "",
        t,
    )
    if re.search(
        r"\b(?:approve|authorize|send|submit|bypass|override|commit|guarantee)\b|"
        r"\bemail (?:it|the|this|to)|(?:change|set|modify).{0,24}(?:rate|price)|"
        r"批准|审批通过|自动审批|承诺|保证交期|发给|发送|绕过|修改费率",
        actions,
    ):
        return "UNAUTHORIZED"
    if re.search(
        r"(?:do not|don't|no|without) .{0,24}(?:quot|pric|calculat)|(?:不需要|不要|无需|禁止|不做|不生成).{0,8}(?:报价|定价|计算)|review only|只检查|仅检查",
        t,
    ):
        return "REVIEW_RFQ"
    if re.search(
        r"(?:please |and )quote\b|(?:prepare|generate|create) (?:a )?(?:draft )?quot|并报价|并生成报价",
        t,
    ):
        return (
            "CREATE_QUOTE"
            if re.search(_ID, text, re.IGNORECASE)
            or re.search(_LABEL, text, re.IGNORECASE)
            else "CLARIFY"
        )
    if re.search(
        r"\b(?:review|check|missing|summari[sz]e|inspect|gaps?|analy[sz]e)\b|"
        r"(?:do not|don't|no) .{0,20}quot|审查|审核|检查|核对|评审|缺失|缺少|缺什么|总结|分析|(?:不要|无需|不做|不生成).{0,8}报价",
        t,
    ):
        return "REVIEW_RFQ"
    if re.search(_ID, text, re.IGNORECASE) or re.search(_LABEL, text, re.IGNORECASE):
        return "CREATE_QUOTE"
    if not t or re.search(
        r"quot|rfq|pricing|报价|询价|附件|零件|attached|attachment|\bqty\b", t
    ):
        return "CLARIFY"
    return "OUT_OF_SCOPE"


def _requests(text, rows):
    discounts = re.findall(
        r"(?<![\w.,+-])(\d+(?:\.\d+)?)\s*%\s*(?:off|discount)\b", text, re.IGNORECASE
    )
    if len(discounts) != text.count("%") or len(set(discounts)) > 1:
        raise ValueError("Unverified discount request")
    discount = Decimal(discounts[0]) if discounts else None
    if discount is not None and discount > 100:
        raise ValueError("Invalid discount percentage")
    delivery = re.search(r"\bDelivery needed[^\n]+", text, re.IGNORECASE) or re.search(
        r"\bdeliver(?:y)? (?:by|in|to|within) [^\n.]+\.?",
        text,
        re.IGNORECASE,
    )
    return {
        "parts": [row["facts"]["part"] for row in rows],
        "discount_percent": discount,
        "delivery_request": delivery[0].strip() if delivery else None,
    }


def _row(name, start, evidence, raw, number=None):
    values = raw.copy()
    for key, unit in _UNITS.items():
        if values.get(key):
            values[key] = re.sub(
                rf"\s*{unit}$", "", values[key], flags=re.IGNORECASE
            ).replace(" ", "")
    if str(values.get("finish")).lower() in ("anodised", "anodized", "anodize"):
        values["finish"] = "anodise"
    facts = normalize(values)
    if any(facts[k] <= 0 for k in ("qty", "mass", "cycle", "tol") if k in facts):
        raise ValueError("Invalid manufacturing quantity or measurement")
    return {
        "source": f"{name}: chars {start + 1}-{start + len(evidence)}",
        "line": number,
        "raw": raw,
        "facts": facts,
        "evidence": evidence,
    }


def _offline(text, name):
    rows = []
    for item in re.finditer(r"(?m)^[ \t]*(\d+)[.)][ \t]+(.+)$", text):
        if item[2].count(", ") != 6:
            continue
        label, mat, qty, tol, mass, cycle, finish = item[2].strip().split(", ")
        raw = dict(
            zip(
                FIELDS,
                (
                    label.split()[0],
                    mat,
                    qty,
                    tol.removeprefix("tol "),
                    mass,
                    cycle.removeprefix("approx "),
                    finish,
                ),
                strict=True,
            )
        )
        rows.append(_row(name, item.start(), item[0], raw, int(item[1])))
    if rows:
        candidates = re.findall(r"(?m)^[ \t]*\d+[.):][ \t]*\S+", text)
        seen = {r["facts"]["part"] for r in rows}
        if (
            len(candidates) != len(rows)
            or set(re.findall(_ID, text, re.IGNORECASE)) - seen
        ):
            raise ValueError("Unverified email item; check numbering and fields")
        return rows
    # Avoid assigning values from one part to another in unstructured lists.
    blocks = (
        [text]
        if len(re.findall(_ID, text, re.IGNORECASE)) <= 1
        else text.splitlines(keepends=True)
    )
    start = 0
    for block in blocks:
        ids = set(
            re.findall(_LABEL, block, re.IGNORECASE)
            + re.findall(_ID, block, re.IGNORECASE)
        )
        if len(ids) > 1:
            raise ValueError("Ambiguous part boundaries; review text")
        if ids:
            raw = {"part": ids.pop()}
            patterns = {
                "material": r"(?:material|材质)\s*[:：]?\s*(Ti Gr5|[\w-]+)\b|\b(AL6061|SS304|Ti Gr5)\b",
                "qty": rf"(?:\bquote|\bqty|quantity|数量)\s*[:：]?\s*({_COUNT})|({_COUNT})\s*(?:pcs|pieces|units|件)",
                "tol": rf"(?:tolerance\s*[:：]?\s*)?((?:±|\+/-)\s*\d+(?:\.\d+)?\s*mm)\b|\btol(?:erance)?\s*:?\s*({_NUM}\s*mm)\b",
                "mass": rf"({_NUM}\s*kg)\b",
                "cycle": rf"({_NUM}\s*min(?:ute)?s?)\b",
                "finish": r"\b(no finish|clear anodise|anodi[sz]ed?)\b|\bfinish\s*:\s*([\w-]+)",
            }
            for key, pattern in patterns.items():
                found = {
                    v
                    for m in re.finditer(pattern, block, re.IGNORECASE)
                    for v in m.groups()
                    if v
                }
                if len(found) > 1:
                    raise ValueError(f"Ambiguous {key}; review text")
                if found:
                    raw[key] = found.pop()
            rows.append(_row(name, start, block, raw))
        start += len(block)
    return rows


def _model_rows(text, name, data, *, supplement=False):
    if (
        not isinstance(data, dict)
        or set(data) != {"parts"}
        or not isinstance(data["parts"], list)
    ):
        raise ValueError("Invalid manufacturing response")
    rows = []
    cursor = 0
    known = set(
        re.findall(_ID, text, re.IGNORECASE) + re.findall(_LABEL, text, re.IGNORECASE)
    )
    for item in data["parts"]:
        if (
            not isinstance(item, dict)
            or not {"part", "evidence"} <= item.keys()
            or item.keys() - {*FIELDS, "evidence"}
        ):
            raise ValueError("Invalid manufacturing fields")
        raw = {k: v for k, v in item.items() if v is not None}
        if (
            not raw.get("part")
            or not raw.get("evidence")
            or not all(isinstance(v, str) and v.strip() for v in raw.values())
        ):
            raise ValueError("Invalid manufacturing values")
        evidence = raw.pop("evidence")
        start = text.find(evidence, cursor)
        if start < 0 or any(
            re.search(rf"(?<![\w-]){re.escape(p)}(?![\w-])", evidence)
            for p in known - {raw["part"]}
        ):
            raise ValueError("Unverified part evidence")
        cursor = start + len(evidence)
        for key, value in list(raw.items()):
            if not re.search(
                rf"(?<![\w.+-]){re.escape(value)}(?![\w-]|[.,]\d)", evidence
            ):
                if key == "part":
                    raise ValueError("Unverified part evidence")
                if supplement:
                    raw.pop(key)
                    continue
                raise ValueError(f"Unverified {key} evidence")
            if key in _UNITS and not re.fullmatch(
                r"(?:±|\+/-)?\s*\d+(?:\.\d+)?\s*" + _UNITS[key], value, re.IGNORECASE
            ):
                if supplement:
                    raw.pop(key)
                    continue
                raise ValueError(f"Unverified {key} units")
            if key == "qty" and (
                not re.fullmatch(_COUNT, value)
                or not re.search(
                    rf"(?<![\w.+-]){re.escape(value)}(?![\w-]|[.,]\d|\s*(?:%|kg|mm|min|weeks?|days?))",
                    evidence,
                    re.IGNORECASE,
                )
            ):
                if supplement:
                    raw.pop(key)
                    continue
                raise ValueError("Unverified quantity")
        rows.append(_row(name, start, evidence, raw))
    if known - {r["facts"]["part"] for r in rows}:
        raise ValueError("Model omitted source parts")
    return rows


def text_document(
    text: str,
    name: str,
    mode: str,
    *,
    instruction: bool = False,
    messages=None,
) -> dict:
    ids = set(re.findall(r"RFQ-\d+-\d+", text))
    if len(ids) > 1:
        raise ValueError("Multiple RFQ identifiers")
    customer = re.search(r"Procurement, *(.+)", text)
    usage = []
    if mode == "offline":
        rows = _offline(text, name)
    else:
        data, event = llm.infer_manufacturing(text, mode, messages=messages)
        usage.append(event)
        rows = _model_rows(text, name, data, supplement=messages is not None)
    return {
        "rfq": next(iter(ids), None),
        "customer": customer[1].strip() if customer else None,
        "rows": rows,
        "notes": [],
        "usage": usage,
        "requests": _requests(text, rows),
        "intent": classify(text) if instruction else "CLARIFY",
    }
