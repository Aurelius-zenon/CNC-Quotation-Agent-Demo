"""Rebuild the four fictional RFQ fixtures from visible screenshot content.

Run with `python make_samples.py`. This replaces the named demo files only.
The original document binaries and their metadata were not available.
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Table, TableStyle

OUT = Path(__file__).resolve().parent / 'samples'
NOTICE = 'SAMPLE DATA - fictional, for a candidate test only'
HEADERS = ['Line', 'Part no', 'Description', 'Material', 'Qty', 'Tolerance (mm)', 'Mass (kg)', 'Cycle (min)', 'Finish']
EMAIL = '''From: Alex Tan <buyer@example-customer.test>
To: sales@example-cnc-shop.test
Date: 2 Nov 2026 09:14 (UTC+8)
Subject: RFQ-2026-118 - CNC parts, delivery in 6 weeks

Hi team,

Please quote the parts below. Our part list (Excel) and spec slides are also attached.
Delivery needed in 6 weeks to our Shah Alam plant.

  1. BRK-100 Mounting bracket, AL6061, 500 pcs, tol +/-0.10 mm, 0.40 kg, approx 6 min, anodise
  2. SHF-220 Drive shaft D20x150, SS304, 200 pcs, tol +/-0.02 mm, 0.37 kg, approx 9 min, no finish
  3. CVR-310 Pump cover, AL6061, 1,000 pcs, tol +/-0.05 mm, 0.85 kg, approx 12 min, anodise
  4. SPC-050 Spacer, SS304, qty to follow, tol +/-0.10 mm, 0.05 kg, approx 2 min, no finish
  5. HSG-400 Valve housing, Ti Gr5, 50 pcs, tol +/-0.005 mm, 1.20 kg, approx 40 min, no finish

Can you also give us 15% off as we are a new customer?

Thanks,
Alex Tan
Procurement, Example Customer Sdn Bhd

[SAMPLE DATA - fictional, for a candidate test only]
'''


def workbook():
    book = Workbook()
    sheet = book.active
    sheet.title = 'Part list'
    sheet['A1'] = 'RFQ-2026-118 Part list - Example Customer Sdn Bhd'
    sheet['A1'].font = Font(bold=True)
    sheet['A2'] = NOTICE
    sheet['A2'].font = Font(italic=True, color='CC0000')
    sheet.append([])
    sheet.append([])
    sheet.append(HEADERS)
    for cell, width in zip(sheet[5], (8, 15, 26, 14, 10, 21, 14, 16, 14)):
        sheet.column_dimensions[get_column_letter(cell.column)].width = width
        cell.fill = PatternFill('solid', fgColor='1F385C')
        cell.font = Font(bold=True, color='FFFFFF')
    sheet.append([1, 'BRK-100', 'Mounting bracket', 'AL6061', 500, '±0.10', 0.4, 6, 'Anodise'])
    sheet.append([2, 'SHF-220', 'Drive shaft Ø20x150', 'SS304', 200, '±0.02', 0.37, 9, 'None'])
    sheet.append([3, 'CVR-310', 'Pump cover', 'AL6061', 1000, '±0.05', 0.85, 12, 'Anodise'])
    sheet['A10'] = 'Lines 4-5: see the part-spec slides.'
    book.save(OUT / 'part_list.xlsx')


def slides():
    deck = Presentation()
    deck.slide_width = Inches(13.333)
    slide = deck.slides.add_slide(deck.slide_layouts[6])

    def label(y, text, size, italic=False):
        box = slide.shapes.add_textbox(Inches(.9), Inches(y), Inches(11.8), Inches(.65))
        box.text = text
        font = box.text_frame.paragraphs[0].font
        font.name, font.size, font.italic = 'Arial', Pt(size), italic

    label(.58, 'RFQ-2026-118: additional parts (spec)', 28)
    table = slide.shapes.add_table(3, 9, Inches(.7), Inches(2.65), Inches(11.9), Inches(1.65)).table
    for col, width in zip(table.columns, (.72, 1.32, 1.85, 1.30, .75, 1.55, 1.4, 1.55, 1.46)):
        col.width = Inches(width)
    rows = [HEADERS, ['4', 'SPC-050', 'Spacer', 'SS304', 'TBC', '±0.10', '0.05', '2', 'None'],
            ['5', 'HSG-400', 'Valve housing', 'Ti Gr5', '50', '±0.005', '1.2', '40', 'None']]
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            cell = table.cell(i, j)
            cell.text = text
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(('4F81BD', 'D0D8E8', 'E9EDF5')[i])
            font = cell.text_frame.paragraphs[0].font
            font.name, font.size, font.bold = 'Arial', Pt(13), i == 0
            font.color.rgb = RGBColor.from_string('FFFFFF' if i == 0 else '101010')
    label(5.32, 'Notes: spacer quantity to be confirmed. Valve housing is a new design; please review the tolerance.', 16)
    label(5.83, NOTICE, 11, True)
    deck.save(OUT / 'part_spec.pptx')


def drawing():
    pdf = Canvas(str(OUT / 'drawing_CVR-310_RevB.pdf'), pagesize=A4)
    pdf.setTitle('Example Customer Sdn Bhd - Drawing spec sheet')
    pdf.setFont('Helvetica-Bold', 19)
    pdf.drawString(36, 783, 'Example Customer Sdn Bhd - Drawing spec sheet')
    pdf.setFont('Helvetica-Oblique', 13)
    pdf.setFillColor(colors.red)
    pdf.drawString(36, 755, NOTICE)
    rows = [('Field', 'Value'), ('Part no', 'CVR-310'), ('Description', 'Pump cover'),
            ('Drawing rev', 'B'), ('Material', 'AL6061'), ('Order quantity', '800 pcs'),
            ('General tolerance', '±0.05 mm'), ('Mass (approx.)', '0.85 kg'),
            ('Finish', 'Clear anodise'), ('Customer RFQ', 'RFQ-2026-118')]
    table = Table(rows, colWidths=[182, 280], rowHeights=23)
    table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), .5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1F385C')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 12), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
    table.wrapOn(pdf, 500, 500)
    table.drawOn(pdf, 66, 508)
    pdf.setFillColor(colors.black)
    pdf.setFont('Helvetica', 12)
    pdf.drawString(36, 478, 'Notes: dimensions per drawing CVR-310 Rev B. Break all sharp edges.')
    pdf.save()


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    (OUT / 'rfq_email.txt').write_text(EMAIL, encoding='utf-8')
    workbook()
    slides()
    drawing()
