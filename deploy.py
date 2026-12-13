"""Build locally by default; AWS mutations require the explicit create command."""

import argparse
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

import boto3

from src.runtime import FILES, ROOT


def config(bucket, key, role, model, name):
    return {
        "agentRuntimeName": name,
        "agentRuntimeArtifact": {
            "codeConfiguration": {
                "code": {"s3": {"bucket": bucket, "prefix": key}},
                "runtime": "PYTHON_3_12",
                "entryPoint": ["server.py"],
            }
        },
        "roleArn": role,
        "networkConfiguration": {"networkMode": "PUBLIC"},
        "protocolConfiguration": {"serverProtocol": "HTTP"},
        "environmentVariables": {"BEDROCK_MODEL_ID": model},
    }


def build():
    output = ROOT / "outputs" / f"runtime-{uuid4().hex[:10]}.zip"
    output.parent.mkdir(exist_ok=True)
    requirements = [
        r
        for r in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if r and not r.startswith("pytest==")
    ]
    with TemporaryDirectory() as directory:
        target = Path(directory)
        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--quiet",
                "--only-binary",
                ":all:",
                "--python-version",
                "3.12",
                "--python-platform",
                "aarch64-manylinux_2_34",
                "--target",
                directory,
                *requirements,
            ],
            check=True,
        )
        with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
            for file in target.rglob("*"):
                if file.is_file() and "__pycache__" not in file.parts:
                    archive.write(file, file.relative_to(target).as_posix())
            for rel in [
                "server.py",
                *[
                    f"src/{n}.py"
                    for n in (
                        "__init__",
                        "main",
                        "inputs",
                        "env",
                        "llm",
                        "pricing",
                        "render",
                        "runtime",
                        "intake",
                        "documents",
                        "text_intake",
                        "webapp",
                    )
                ],
                *[f"samples/{name}" for name in FILES],
            ]:
                archive.write(ROOT / rel, rel)
    print("Built", output, output.stat().st_size, "bytes")
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["build", "create", "status"])
    args = parser.parse_args()
    if args.action == "build":
        build()
        return
    region = os.environ["AWS_REGION"]
    control = boto3.client("bedrock-agentcore-control", region_name=region)
    if args.action == "status":
        result = control.get_agent_runtime(agentRuntimeId=os.environ["RUNTIME_ID"])
    else:
        bucket = os.environ["RUNTIME_BUCKET"]
        key = f"quotation/{uuid4().hex}.zip"
        cfg = config(
            bucket,
            key,
            os.environ["RUNTIME_ROLE_ARN"],
            os.environ["BEDROCK_MODEL_ID"],
            os.environ["RUNTIME_NAME"],
        )
        package = build()
        boto3.client("s3", region_name=region).upload_file(str(package), bucket, key)
        print("Uploaded", key)
        result = control.create_agent_runtime(**cfg)
    print(
        json.dumps(
            {
                k: result.get(k)
                for k in (
                    "agentRuntimeId",
                    "agentRuntimeArn",
                    "status",
                    "failureReason",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
