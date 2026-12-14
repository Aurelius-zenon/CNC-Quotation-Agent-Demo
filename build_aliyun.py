"""Build both deployment packages from the repository root (needs Python and uv)."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

DIST = Path("dist")
SELF_CONTAINED = DIST / "cnc-quotation-agent-aliyun-selfcontained.zip"
SOURCE_ONLY = DIST / "cnc-quotation-agent-agentcore.zip"

CODE = [
    "aliyun_server.py",
    "app.py",
    "DEPLOY.md",
    "requirements.txt",
    *[
        f"src/{name}.py"
        for name in (
            "__init__",
            "env",
            "inputs",
            "llm",
            "main",
            "pricing",
            "render",
            "runtime",
            "sessions",
            "webapp",
            "intake",
            "documents",
            "text_intake",
        )
    ],
    *[
        f"samples/{name}"
        for name in (
            "rfq_email.txt",
            "part_list.xlsx",
            "part_spec.pptx",
            "drawing_CVR-310_RevB.pdf",
            "cases/email_clean.txt",
            "cases/drawing_BRK-900_RevA.pdf",
        )
    ],
    *[f"web/{name}" for name in ("index.html", "styles.css", "app.js", "favicon.svg")],
]

RUNTIME_DEPS = [
    line
    for line in Path("requirements.txt").read_text().splitlines()
    if line and not line.startswith(("pytest==", "boto3=="))
]


def source_only():
    with ZipFile(SOURCE_ONLY, "w", ZIP_DEFLATED) as z:
        for name in CODE:
            z.write(name)
    return SOURCE_ONLY


def self_contained():
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / "linux"
        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "-q",
                "--no-config",
                "--target",
                str(target),
                "--python-version",
                "3.12",
                "--python-platform",
                "x86_64-manylinux_2_28",
                "--only-binary",
                ":all:",
                *RUNTIME_DEPS,
            ],
            check=True,
        )
        with ZipFile(SELF_CONTAINED, "w", ZIP_DEFLATED) as z:
            for name in CODE:
                z.write(name)
            for p in target.rglob("*"):
                rel = p.relative_to(target)
                if (
                    p.is_file()
                    and rel.parts[0] not in ("bin", "Scripts")
                    and p.suffix != ".pyc"
                ):
                    z.write(p, rel)
    return SELF_CONTAINED


def check():
    for package, native in ((SOURCE_ONLY, False), (SELF_CONTAINED, True)):
        with ZipFile(package) as z:
            assert z.testzip() is None, package
            names = z.namelist()
            assert not any(
                n.startswith(("access_key/", ".venv/", "tests/", "docs/", "dist/"))
                or n.endswith((".env", ".pyd", ".exe"))
                for n in names
            ), package
            libs = [n for n in names if n.endswith(".so")]
            if native:
                assert libs, package
                assert all(z.open(n).read(20)[18:20] == b"\x3e\0" for n in libs), (
                    package
                )
            else:
                assert not libs, package
            print(
                package,
                package.stat().st_size,
                "bytes",
                len(names),
                "entries",
                len(libs),
                "native",
            )


if __name__ == "__main__":
    source_only()
    self_contained()
    check()
