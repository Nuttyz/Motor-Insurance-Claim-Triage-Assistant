"""Build or verify the submission ZIP from an explicit source distribution.

Uses only the standard library. Model weights, credentials and the working tree are
never collected wholesale. The manifest hashes payload files and excludes itself.
"""

import argparse
import hashlib
import json
import re
import tarfile
import zipfile
from datetime import date
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "motor_claim_triage_submission"
DESIGN = "deliverables/motor_insurance_claim_triage_solution_design_updated_v4"
MANIFEST = "SUBMISSION_MANIFEST.json"
REQUIRED = (
    "README.md",
    "START_HERE.md",
    "pyproject.toml",
    "requirements.lock",
    ".env.example",
    "streamlit_app.py",
    "docs/solution_design.pdf",
    "docs/solution_design.md",
    "docs/limitations.md",
    "docs/assumptions.md",
    "docs/submission_guide.md",
    "reports/test_results.md",
    "reports/test_results.json",
    "reports/submission/verification.json",
    "reports/submission/requirements_review.md",
    "reports/submission/requirements_checks.json",
    "reports/submission/wheel_verification.json",
    "scripts/start_ollama.sh",
    "scripts/build_solution_design.py",
    "src/claim_triage/resources/policy_rules.json",
    "src/claim_triage/resources/prompts/interpret_ollama_v7.md",
    "src/claim_triage/resources/prompts/explain_v7.md",
)
PATTERNS = (
    re.compile(rb"\bsk-[A-Za-z0-9_-]{12,}"),
    re.compile(rb"\b(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}"),
    re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def inspect_payload(payload):
    for name, body in payload.items():
        path = PurePosixPath(name)
        forbidden_parts = {
            ".git",
            ".venv",
            "venv",
            "node_modules",
            "__pycache__",
            ".pytest_cache",
            ".ruff_cache",
            "tmp",
            "logs",
            ".idea",
            ".vscode",
        }
        if (
            path.is_absolute()
            or ".." in path.parts
            or "\\" in name
            or any(part in forbidden_parts for part in path.parts)
            or path.name in {".env", "secrets.toml", ".DS_Store", "CONTINUATION_NOTES.md"}
            or (path.name.startswith(".env.") and path.name != ".env.example")
            or name.startswith("reports/local/")
            or name.endswith((".pyc", ".pyo", ".safetensors", ".gguf"))
            or name == "2026 AI Engineer test case.pdf"
        ):
            raise ValueError(f"Private, temporary or unrelated path: {name}")
        if any(pattern.search(body) for pattern in PATTERNS):
            raise ValueError(f"Credential-shaped content requires review: {name}")
    if not set(REQUIRED) <= payload.keys():
        raise ValueError("Required submission artifacts are missing")


def verify(path):
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("ZIP CRC check failed")
        names = archive.namelist()
        if len(names) != len(set(names)) or any(not n.startswith(PREFIX + "/") for n in names):
            raise ValueError("Duplicate or unexpected ZIP root")
        payload = {name[len(PREFIX) + 1 :]: archive.read(name) for name in names}
        manifest = json.loads(payload.pop(MANIFEST))
    inspect_payload(payload)
    expected = {name: digest(body) for name, body in sorted(payload.items())}
    if manifest["payload_sha256"] != expected or manifest["payload_file_count"] != len(payload):
        raise ValueError("Payload differs from its manifest")
    design_source = manifest["design_alias"]["solution_design.pdf"]
    if design_source not in {"docs/solution_design.pdf", DESIGN + ".pdf"}:
        raise ValueError("Unexpected design PDF source")
    if payload["solution_design.pdf"] != payload[design_source]:
        raise ValueError("Root design differs from canonical PDF")
    return {
        "archive": path.name,
        "payload_files": len(payload),
        "crc": "passed",
        "manifest": "passed",
        "credential_patterns": "none",
        "private_paths": "none",
        "sha256": digest(path.read_bytes()),
        "bytes": path.stat().st_size,
    }


def package(source, output):
    if output.exists():
        raise FileExistsError("Submission destination already exists; choose a new filename")
    payload = {}
    with tarfile.open(source) as archive:
        for member in archive.getmembers():
            if member.isdir():
                continue
            if not member.isfile() or "/" not in member.name:
                raise ValueError("Source archive contains a nonregular entry")
            name = member.name.split("/", 1)[1]
            if name in payload:
                raise ValueError("Duplicate source entry")
            payload[name] = archive.extractfile(member).read()
    inspect_payload(payload)
    for extension in (".pdf", ".docx", ".pptx"):
        if DESIGN + extension not in payload:
            raise ValueError(f"Missing submission design file: {DESIGN}{extension}")
    release_date = date.today()
    payload["solution_design.pdf"] = payload[DESIGN + ".pdf"]
    manifest = {
        "artifact_kind": "assignment_submission_manifest",
        "date": release_date.isoformat(),
        "root": PREFIX,
        "source_archive": source.name,
        "source_archive_sha256": digest(source.read_bytes()),
        "payload_file_count": len(payload),
        "manifest_excludes_itself": True,
        "design_alias": {"solution_design.pdf": DESIGN + ".pdf"},
        "payload_sha256": {name: digest(body) for name, body in sorted(payload.items())},
        "scope": "Local preparation only; no external submission or publication",
    }
    payload[MANIFEST] = (json.dumps(manifest, indent=2) + "\n").encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with output.open("xb") as stream:
            created = True
            with zipfile.ZipFile(
                stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
            ) as archive:
                for name, body in sorted(payload.items()):
                    info = zipfile.ZipInfo(
                        f"{PREFIX}/{name}", date_time=(*release_date.timetuple()[:3], 0, 0, 0)
                    )
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    archive.writestr(info, body)
        return verify(output)
    except Exception:
        # Remove only the incomplete output created exclusively by this invocation.
        if created:
            output.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, default=ROOT / "dist/motor_claim_triage-0.1.0.tar.gz"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / f"dist/motor_claim_triage_submission_{date.today()}.zip",
    )
    parser.add_argument("--verify", type=Path, help="Verify an existing ZIP without writing")
    args = parser.parse_args()
    result = verify(args.verify) if args.verify else package(args.source, args.output)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
