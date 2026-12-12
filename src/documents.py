"""Bounded, request-local RFQ uploads. No client-supplied filesystem paths."""

import base64
import csv
import re
from email import policy
from email.parser import BytesParser
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from .inputs import normalize, read


def csv_rows(text, name):
    aliases = {
        "part no": "part",
        "part number": "part",
        "quantity": "qty",
        "tolerance (mm)": "tol",
        "mass (kg)": "mass",
        "cycle (min)": "cycle",
    }
    reader = csv.reader(StringIO(text), strict=True)
    fields = [
        aliases.get(k.strip().lower(), k.strip().lower()) for k in next(reader, [])
    ]
    if (
        "part" not in fields
        or len(set(fields)) != len(fields)
        or set(fields)
        - {
            "line",
            "description",
            "part",
            "qty",
            "tol",
            "mass",
            "cycle",
            "material",
            "finish",
        }
    ):
        raise ValueError("Check CSV headers and units")
    rows = []
    for n, values in enumerate(reader, 2):
        if not values:
            continue
        raw = dict(zip(fields, values, strict=True))
        number = raw.pop("line", None)
        raw.pop("description", None)
        rows.append(
            {
                "line": int(number) if number else None,
                "source": f"{name}: row {n}",
                "facts": normalize(raw),
                "raw": raw,
            }
        )
    if not rows:
        raise ValueError("Empty CSV")
    return rows


def documents(files, mode):
    from .text_intake import text_document

    seen = set()
    queue = []
    limit = 8 * 1024**2
    total = 0
    for item in files:
        if (
            not isinstance(item, dict)
            or set(item) != {"name", "data"}
            or not isinstance(item["data"], str)
        ):
            raise ValueError("Expected name and base64 data")
        data = base64.b64decode(item["data"], validate=True)
        total += len(data)
        if total > limit:
            raise ValueError("File limit: 8 MiB")
        queue.append((item["name"], data))
    plans = []
    while queue:
        if len(queue) + len(plans) > 6:
            raise ValueError("At most six files including email attachments")
        name, data = queue.pop(0)
        if (
            not isinstance(name, str)
            or not name.isprintable()
            or len(name) > 160
            or any(c in name for c in '/\\:<>|?*"')
            or re.match(
                r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", name, re.IGNORECASE
            )
            or name.casefold() in seen
        ):
            raise ValueError("Unsafe or duplicate attachment name")
        seen.add(name.casefold())
        ext = Path(name).suffix.lower()
        if ext == ".eml":
            msg = BytesParser(policy=policy.default).parsebytes(data)
            body = msg.get_body(preferencelist=("plain",))
            if msg.defects or not msg.keys() or (not body and not msg.is_multipart()):
                raise ValueError("Expected plain text MIME email")
            contents = body.get_content() if body else ""
            if msg["Subject"]:
                contents = f"Subject: {msg['Subject']}\n{contents}"
            attachments = []
            for part in msg.iter_attachments():
                if part.is_multipart() or not part.get_filename():
                    raise ValueError("Unsupported MIME attachment")
                attachments.append((part.get_filename(), part.get_payload(decode=True)))
            if not contents.strip() and not attachments:
                raise ValueError("Missing plain email body")
            queue[:0] = attachments
            data = contents.encode()
        elif ext in (".xlsx", ".pptx"):
            try:
                with ZipFile(BytesIO(data)) as z:
                    if (
                        len(z.infolist()) > 2000
                        or sum(i.file_size for i in z.infolist()) > 32 * 1024**2
                    ):
                        raise ValueError("Office file size exceeds limit")
            except BadZipFile as e:
                raise ValueError("Invalid Office file") from e
        elif ext == ".pdf":
            if not data.startswith(b"%PDF"):
                raise ValueError("Expected a digital PDF")
        elif ext not in (".txt", ".csv"):
            raise ValueError("Unsupported file type")
        plans.append((name, ext, data))
    docs = []
    with TemporaryDirectory() as tmp:
        for n, (name, ext, data) in enumerate(plans):
            if ext in (".txt", ".eml", ".csv"):
                text = data.decode("utf-8-sig")
                if "\x00" in text or len(text) > 100000:
                    raise ValueError("Invalid or oversized text")
                doc = (
                    {"rows": csv_rows(text, name)}
                    if ext == ".csv"
                    else text_document(text, name, mode)
                )
            else:
                path = Path(tmp) / f"input{n}{ext}"
                path.write_bytes(data)
                try:
                    doc = read(path, mode)
                except Exception as e:
                    raise ValueError(f"Cannot verify layout: {name}") from e
                for row in doc["rows"]:
                    row["source"] = row["source"].replace(path.name, name, 1)
            docs.append(
                {
                    "rows": [],
                    "notes": [],
                    "requests": {},
                    "usage": [],
                    "rfq": None,
                    "customer": None,
                    **doc,
                    "name": name,
                    "kind": ext[1:].upper(),
                    "status": "READ",
                }
            )
    return docs
