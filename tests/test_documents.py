import base64
import sys
from email.message import EmailMessage
from io import BytesIO
from unittest import TestCase
from unittest.mock import Mock, patch
from zipfile import ZIP_DEFLATED, ZipFile

from openpyxl import Workbook

from src.documents import documents

CSV = b'part,material,qty,tol,mass,cycle,finish\nP-1,Steel,"1,200",0.1,2,3,no finish\n'


def upload(name, data=CSV):
    return {"name": name, "data": base64.b64encode(data).decode()}


class DocumentsTests(TestCase):
    def test_csv(self):
        (doc,) = documents([upload("parts.CSV")], "offline")
        self.assertEqual(doc["status"], "READ")
        self.assertEqual(doc["kind"].lower(), "csv")
        (row,) = doc["rows"]
        self.assertIn("parts.CSV", row["source"])
        self.assertEqual(row["raw"]["qty"], "1,200")
        self.assertEqual(row["facts"]["qty"], 1200)
        self.assertEqual(row["facts"]["finish"], "none")

    def test_email_attachments_and_text(self):
        msg = EmailMessage()
        msg.set_content("Please quote")
        msg.add_alternative("<p>Please quote</p>", subtype="html")
        msg.add_attachment(CSV, maintype="text", subtype="csv", filename="parts.csv")
        adapter = Mock()
        adapter.text_document.side_effect = lambda text, name, mode: {
            "notes": [text.strip()]
        }
        with patch.dict(sys.modules, {"src.text_intake": adapter}):
            docs = documents(
                [upload("a.eml", msg.as_bytes()), upload("b.txt", b"Hi")], "offline"
            )
        self.assertEqual([d["name"] for d in docs], ["a.eml", "parts.csv", "b.txt"])
        self.assertEqual(docs[0]["notes"], ["Please quote"])
        self.assertEqual(docs[2]["notes"], ["Hi"])
        self.assertEqual(docs[0]["requests"], {})

    def test_attachment_validation(self):
        for names in [["../parts.csv"], ["bad.exe"], [f"{i}.csv" for i in range(6)]]:
            msg = EmailMessage()
            msg.set_content("Please quote")
            for name in names:
                msg.add_attachment(CSV, maintype="text", subtype="csv", filename=name)
            with self.assertRaises(ValueError):
                documents([upload("a.eml", msg.as_bytes())], "offline")

    def test_xlsx_layout(self):
        book = Workbook()
        sheet = book.active
        sheet["A1"] = "RFQ-123-4 - Customer"
        sheet["A4"] = "Parts"
        sheet.append(
            [
                "Line",
                "Part no",
                "Description",
                "Material",
                "Qty",
                "Tolerance (mm)",
                "Mass (kg)",
                "Cycle (min)",
                "Finish",
            ]
        )
        sheet.append([1, "A", "", "Steel", 2, 3, 4, 5, "none"])
        data = BytesIO()
        book.save(data)
        (doc,) = documents([upload("a.xlsx", data.getvalue())], "offline")
        self.assertEqual(doc["rfq"], "RFQ-123-4")
        self.assertEqual(doc["rows"][0]["facts"]["part"], "A")

    def test_malformed(self):
        for file in [
            None,
            {},
            {"name": "a.csv", "data": "??"},
            upload("a.eml"),
            upload("a.xlsx"),
            upload("a.pptx"),
            upload("a.pdf"),
            upload("a.exe"),
            upload("a.csv", b"part,qty\na,3,4"),
            upload("a.csv", b"part,part\na,b"),
            upload("a.csv", b"part,qty\na,no"),
            upload("a.csv", b"part,qty"),
            upload("a.txt", b"\0"),
            upload("../a.csv"),
            upload("C:\\a.csv"),
            upload("CON.csv"),
        ]:
            with self.subTest(file=file), self.assertRaises(ValueError):
                documents([upload("ok.csv"), file], "offline")

    def test_limits(self):
        with self.assertRaises(ValueError):
            documents([upload(f"{i}.csv") for i in range(7)], "offline")
        with self.assertRaisesRegex(ValueError, "8 MiB"):
            documents(
                [upload("a.txt", b"a" * (8 * 1024**2)), upload("b.csv")], "offline"
            )
        data = BytesIO()
        with ZipFile(data, "w", ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", "x")
            archive.writestr("ppt/presentation.xml", b"x" * (33 * 1024**2))
        with self.assertRaisesRegex(ValueError, "size"):
            documents([upload("a.pptx", data.getvalue())], "offline")
