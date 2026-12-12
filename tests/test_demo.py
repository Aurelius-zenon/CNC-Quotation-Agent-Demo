import json
from decimal import Decimal as D
from pathlib import Path

import pdfplumber
import pytest

EMAIL, XLS, PPT, PDF = [
    Path("samples") / name
    for name in (
        "rfq_email.txt",
        "part_list.xlsx",
        "part_spec.pptx",
        "drawing_CVR-310_RevB.pdf",
    )
]


@pytest.mark.parametrize(
    "qty,tol,discount,rate",
    [
        (499, ".02", 0, "3.5"),
        (500, ".05", 5, "2"),
        (999, ".049", 5, "3.5"),
        (1000, ".1", 8, "2"),
    ],
)
def test_price(qty, tol, discount, rate):
    from src.pricing import Line, price

    p = price(
        Line(
            part="A",
            qty=qty,
            tol=tol,
            mass=".4",
            cycle=6,
            finish="anodise",
            material="AL6061",
        )
    )
    assert (p["discount"], p["machine_rate"]) == (discount, D(rate))


@pytest.mark.parametrize(
    "files,total,count",
    [
        ([EMAIL], "74679.00", 5),
        ([XLS, PPT], "74679.00", 5),
        ([EMAIL, XLS, PPT, PDF], "24329.00", 5),
        ([PDF, PPT, XLS, EMAIL, XLS], "24329.00", 5),
        ([PDF], None, 1),
    ],
)
def test_runs(files, total, count, tmp_path):
    from src.main import run

    run(files, "offline", tmp_path)
    r = json.loads((tmp_path / "review.json").read_text())
    assert r["subtotal"] == total and len(r["lines"]) == count
    assert bool(r["usage"]) is False
    codes = {i["code"] for i in r["issues"]}
    assert ("DISCOUNT_EXCEPTION" in codes) == (EMAIL in files)
    assert ("LARGE_QUOTE" in codes) == (total == "74679.00")
    if count == 5:
        assert {"NO_MACHINE_RATE", "NO_MATERIAL_RATE", "MISSING_QTY"} <= codes
        costs = [D(l["price"]["cost"]) for l in r["lines"] if l["price"]]
        assert costs == [D("21.20"), D("40.89")] + (
            [D("41.05")] if PDF not in files else []
        )
    reply = (tmp_path / "reply.txt").read_text()
    if total == "24329.00":
        assert "800" in reply and "1,000" in reply and "SPEC_CONFLICT" in codes
    with pdfplumber.open(tmp_path / "quote.pdf") as doc:
        text = doc.pages[0].extract_text()
        assert (
            "DRAFT" in text
            and ("Not determined" if not total else f"{D(total):,.2f}") in text
        )


def test_no_fallback(tmp_path, monkeypatch):
    from src.main import run

    monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    with pytest.raises(Exception, match="BEDROCK_MODEL_ID"):
        run([EMAIL], "bedrock", tmp_path)
    assert not (tmp_path / "quote.pdf").exists()
