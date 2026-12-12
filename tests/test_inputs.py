from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import load_workbook
from pptx import Presentation
from reportlab.platypus import SimpleDocTemplate, Table

from src.inputs import read
from src.main import run

S = Path("samples")
XLS = S / "part_list.xlsx"
PPT = S / "part_spec.pptx"


def email(tmp_path, old, new):
    path = tmp_path / "case.txt"
    text = (S / "rfq_email.txt").read_text(encoding="utf8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf8")
    return path


def test_excel_columns(tmp_path):
    b = load_workbook(XLS)
    for row in b.worksheets[0].iter_rows(min_row=5, max_row=8):
        row[6].value, row[7].value = row[7].value, row[6].value
    f = tmp_path / "swap.xlsx"
    b.save(f)
    assert run([f, PPT], "offline", tmp_path / "out")["subtotal"] == 74679


def test_sheet(tmp_path):
    b = load_workbook(XLS)
    b.copy_worksheet(b.worksheets[0])["E6"] = 99
    b.active = 1
    f = tmp_path / "active.xlsx"
    b.save(f)
    assert read(f, "offline")["rows"][0]["facts"]["qty"] == 500


def test_ppt_columns(tmp_path):
    p = Presentation(PPT)
    table = next(s.table for s in p.slides[0].shapes if s.has_table)
    for row in table.rows:
        a, b = row.cells[6], row.cells[7]
        a.text, b.text = b.text, a.text
    f = tmp_path / "swap.pptx"
    p.save(f)
    assert read(f, "offline")["rows"][0]["facts"]["mass"] == Decimal("0.05")


@pytest.mark.parametrize("prefix", ["3.\t", "3) "])
def test_numbering(tmp_path, prefix):
    f = email(tmp_path, "3. CVR", prefix + "CVR")
    r = run([f], "offline", tmp_path / "out")
    assert len(r["lines"]) == 5 and r["subtotal"] == 74679


def test_unreadable_item(tmp_path):
    with pytest.raises(ValueError, match="item"):
        read(email(tmp_path, "3. CVR", "3: CVR"), "offline")


@pytest.mark.parametrize(
    "request_text,value",
    [("12.5% off", "12.5"), ("15.0% off", "15.0"), ("a 15% discount", "15")],
)
def test_discount(tmp_path, request_text, value):
    f = email(tmp_path, "15% off", request_text)
    out = tmp_path / "out"
    r = run([f], "offline", out)
    assert r["requests"]["discount_percent"] == Decimal(value)
    assert r["subtotal"] == 74679
    assert any(i["code"] == "DISCOUNT_EXCEPTION" for i in r["issues"])
    assert value + "%" in (out / "reply.txt").read_text()


def drawing(tmp_path, rev, rows):
    path = tmp_path / f"{rev}.pdf"
    data = [
        ["Example Customer Sdn Bhd", ""],
        ["Customer RFQ", "RFQ-2026-118"],
        ["Drawing rev", rev],
        ["Part no", "CVR-310"],
        ["Material", "AL6061"],
        ["Mass (approx.)", "0.85 kg"],
        ["Finish", "Anodise"],
        ["General tolerance", "0.05 mm"],
        *rows,
    ]
    SimpleDocTemplate(str(path)).build(
        [Table(data, style=[("GRID", (0, 0), (-1, -1), 1, "black")])]
    )
    return path


@pytest.mark.parametrize("nums", [(800, 1000), (1000, 800)])
def test_duplicate_field(tmp_path, nums):
    f = drawing(tmp_path, "B", [["Order quantity", str(n) + " pcs"] for n in nums])
    r = run([XLS, PPT, f], "offline", tmp_path / "out")
    assert r["subtotal"] == 24329
    assert any(i["code"] == "SPEC_CONFLICT" for i in r["issues"])
    assert {e["raw"]["qty"] for e in r["lines"][2]["evidence"]} >= {
        "800 pcs",
        "1000 pcs",
    }


def test_revisions(tmp_path):
    a = drawing(tmp_path, "C", [["Cycle", "12"]])
    b = drawing(tmp_path, "D", [["Order quantity", "800 pcs"]])
    r = run([a, b], "offline", tmp_path / "out")
    assert r["subtotal"] is None
    assert any(i["code"] == "REVISION_CONFLICT" for i in r["issues"])
