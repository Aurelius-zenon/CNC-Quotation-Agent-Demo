"""Build extra CNC RFQ test fixtures under samples/cases/.

Run with `python make_cases.py`. These are fictional sample data for candidate
testing only. Cases E and F are bundled into the AgentCore package (runtime
CASES); the CSV and EML fixtures are exercised through file upload.
"""
from email.message import EmailMessage
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Table, TableStyle

OUT = Path(__file__).resolve().parent / "samples" / "cases"
NOTICE = "SAMPLE DATA - fictional, for a candidate test only"

# --- Case E: clean two-part email (happy path, all lines price) -------------
EMAIL_CLEAN = """From: Lee Wei <buyer@metropolitan-mfg.test>
To: sales@example-cnc-shop.test
Date: 5 Dec 2026 10:00 (UTC+8)
Subject: RFQ-2026-205 - Clean repeat order

Hi team,

Please quote the parts below.

  1. BRK-210 Panel bracket, AL6061, 1,000 pcs, tol +/-0.10 mm, 0.50 kg, approx 8 min, anodise
  2. SHF-230 Shaft collar, SS304, 500 pcs, tol +/-0.05 mm, 0.30 kg, approx 5 min, no finish

Thanks,
Lee Wei
Procurement, Metropolitan Mfg Sdn Bhd

[SAMPLE DATA - fictional, for a candidate test only]
"""


def email_clean():
    (OUT / "email_clean.txt").write_text(EMAIL_CLEAN, encoding="utf-8")


# --- Case F: complete single-part drawing (prices; contrasts with case D) ---
def drawing_complete():
    pdf = Canvas(str(OUT / "drawing_BRK-900_RevA.pdf"), pagesize=A4, invariant=1)
    pdf.setTitle("Metropolitan Mfg Sdn Bhd - Drawing spec sheet")
    pdf.setFont("Helvetica-Bold", 19)
    pdf.drawString(36, 783, "Metropolitan Mfg Sdn Bhd - Drawing spec sheet")
    pdf.setFont("Helvetica-Oblique", 13)
    pdf.setFillColor(colors.red)
    pdf.drawString(36, 755, NOTICE)
    rows = [
        ("Field", "Value"),
        ("Part no", "BRK-900"),
        ("Description", "Heavy bracket"),
        ("Drawing rev", "A"),
        ("Material", "AL6061"),
        ("Order quantity", "500 pcs"),
        ("General tolerance", "+/-0.10 mm"),
        ("Mass (approx.)", "0.40 kg"),
        ("Cycle", "6 min"),
        ("Finish", "Clear anodise"),
        ("Customer RFQ", "RFQ-2026-206"),
    ]
    table = Table(rows, colWidths=[182, 280], rowHeights=23)
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F385C")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 12),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    table.wrapOn(pdf, 500, 500)
    table.drawOn(pdf, 66, 508)
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica", 12)
    pdf.drawString(36, 478, "Notes: dimensions per drawing BRK-900 Rev A. Break all sharp edges.")
    pdf.save()


# --- Upload fixture: mixed CSV (one priced, two held) -----------------------
CSV_MIXED = """line,part no,description,material,qty,tolerance (mm),mass (kg),cycle (min),finish
1,VAL-1,Spacer,AL6061,300,±0.10,0.40,6,anodise
2,VAL-2,Plate,SS304,,±0.10,0.20,4,none
3,VAL-3,Housing,Ti Gr5,100,±0.10,1.00,10,none
"""


def csv_mixed():
    (OUT / "part_list_mixed.csv").write_text(CSV_MIXED, encoding="utf-8-sig")


# --- Upload fixture: single-part .eml (reproduces the BRK-200 anchor) -------
EML_BODY = """Please quote 600 aluminium mounting brackets, part number BRK-200.
Material AL6061, 0.40 kg each, machining time 6 minutes, tolerance +/-0.10 mm,
anodised finish. Please provide a draft quotation only.

Procurement, Metropolitan Mfg Sdn Bhd
"""


def eml_single():
    msg = EmailMessage()
    msg["From"] = "Lee Wei <buyer@metropolitan-mfg.test>"
    msg["To"] = "sales@example-cnc-shop.test"
    msg["Date"] = "6 Dec 2026 09:30 (UTC+8)"
    msg["Subject"] = "RFQ-2026-207 - Mounting brackets quote"
    msg.set_content(EML_BODY)
    (OUT / "rfq_single.eml").write_bytes(bytes(msg))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    email_clean()
    drawing_complete()
    csv_mixed()
    eml_single()
    for name in ("email_clean.txt", "drawing_BRK-900_RevA.pdf",
                 "part_list_mixed.csv", "rfq_single.eml"):
        p = OUT / name
        print(f"{name}\t{p.stat().st_size} bytes")
