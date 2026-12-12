import json
from datetime import date, timedelta
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table


def render(r, out):
    today = date.today()
    r["date"] = today.isoformat()
    r["valid_until"] = (today + timedelta(days=30)).isoformat()
    amount = (
        f"MYR {r['subtotal']:,.2f}" if r["subtotal"] is not None else "Not determined"
    )
    styles = getSampleStyleSheet()

    def para(text, style="BodyText"):
        return Paragraph(escape(text), styles[style])

    story = [
        para("DRAFT    /    CNC quotation", "Title"),
        para(f"{r['quote']}   |   {r['rfq']}   |   {r['customer']}", "Heading3"),
        para(
            f"Proposed issue: {today}    /    Valid through {r['valid_until']} (30 days)"
        ),
        Spacer(1, 18),
    ]
    rows = [["Part", "Material", "Qty", "Net unit", "Discount", "Total (MYR)"]]
    holds = []
    for line in r["lines"]:
        f, p = line["facts"], line["price"]
        money = (
            [f"{p['net']:,.2f}", f"{p['discount']}%", f"{p['total']:,.2f}"]
            if p
            else ["-", "-", "-"]
        )
        rows.append(
            [line["part"], f.get("material", "-"), str(f.get("qty", "TBC")), *money]
        )
        if not p:
            holds.append(para(line["part"] + "   /   " + "; ".join(line["holds"])))
    story.extend(
        [
            Table(
                rows,
                [78, 78, 52, 80, 76, 96],
                repeatRows=1,
                style=[
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173854")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#eef3f7")],
                    ),
                    ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ],
            ),
            para("Priced subtotal: " + amount, "Heading2"),
            para(
                "Discounts shown are included. Tax and freight excluded. Held items are not included in the subtotal. Delivery subject to confirmation."
            ),
        ]
    )
    if holds:
        story.extend([para("On hold", "Heading2"), *holds])
    story.extend(
        [Spacer(1, 18), para("For review only. Not an approved offer.", "Heading3")]
    )
    SimpleDocTemplate(str(out / "quote.pdf"), leftMargin=54, rightMargin=54).build(
        story
    )
    reply = [
        f"Subject: Re: {r['rfq']} | Quotation review",
        "",
        "Dear Procurement Team,",
        "",
        f"Please review the accompanying draft {r['quote']}. Priced lines only: {amount}."
        if r["subtotal"] is not None
        else "We need clarification before quoting.",
    ]
    for issue in r["issues"]:
        if issue["owner"] == "Customer":
            reply.append(f"{issue['scope']}: Please {issue['next_action'].lower()}.")
    if any(
        i["owner"] in ("Engineering", "Procurement", "Estimator") for i in r["issues"]
    ):
        reply.append(
            "Outstanding technical and costing details are under internal review."
        )
    req = r["requests"]
    if req.get("discount_percent"):
        reply.append(
            f"Your {req['discount_percent']}% discount request is under review and has not been applied."
        )
    if req.get("delivery_request"):
        reply.append(
            f"Your request: {req['delivery_request']} Timing remains subject to production confirmation."
        )
    (out / "reply.txt").write_text(
        "\n".join(reply + ["", "Regards,", "Sales Team"]), encoding="utf8"
    )
    (out / "review.json").write_text(
        json.dumps(r, indent=2, default=str, ensure_ascii=False), encoding="utf8"
    )
