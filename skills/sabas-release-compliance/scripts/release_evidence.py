"""Check that release decisions refer to the exact artifact and revision.

This tool validates local records; it does not run scanners, verify signatures,
or interpret legal obligations. A ready evidence record is not release approval.
"""

import hashlib
import json
from pathlib import Path
import re
import sys

COMMON = ("tests", "static_analysis", "secrets", "dependencies", "licenses", "integrity")
SIGNED = ("sbom", "provenance")
STATES = {"pass", "fail", "not_verified", "not_applicable"}
# Only these controls can be inapplicable (e.g. no runtime dependencies).
EXEMPTIBLE = {"dependencies", "static_analysis"}
MAX_INPUT = 256_000


def matches(pattern, value):
    """Check a complete string without accepting numbers or control characters."""
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def unique_object(pairs):
    """Reject ambiguous JSON input rather than silently accepting the last value."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key")
        result[key] = value
    return result


def assess(record, actual_digest):
    """Return only structured verdicts, never the input evidence or logs."""
    if not isinstance(record, dict):
        raise ValueError("Expected object")
    profile = record.get("profile")
    revision = record.get("commit")
    digest = record.get("artifact_sha256")
    checks = record.get("checks")
    if profile not in ("community", "signed"):
        raise ValueError("Invalid profile")
    if not matches(r"[a-f0-9]{40}", revision) or not matches(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid reference")
    if not isinstance(checks, dict) or set(checks) - set(COMMON + SIGNED):
        raise ValueError("Invalid checks")
    if actual_digest != digest:
        return {"decision": "blocked", "checks": {"artifact": "digest_mismatch"}}

    results = {}
    for name in COMMON + (SIGNED if profile == "signed" else ()):
        check = checks.get(name)
        if not isinstance(check, dict):
            results[name] = "not_verified"
            continue
        status = check.get("status")
        if not isinstance(status, str) or status not in STATES:
            raise ValueError("Invalid status")
        # A stale report does not apply to the release, regardless of its verdict.
        if check.get("commit") != revision or check.get("artifact_sha256") != digest:
            results[name] = "wrong_artifact"
        elif not matches(r"[A-Za-z0-9][A-Za-z0-9._:/-]{1,149}", check.get("evidence_id")):
            results[name] = "missing_evidence"
        elif status == "not_applicable" and (
                name not in EXEMPTIBLE or not isinstance(check.get("reason"), str)
                or not 12 <= len(check["reason"].strip()) <= 500):
            results[name] = "unjustified_exemption"
        else:
            results[name] = status
    decision = "ready_for_review" if set(results.values()) <= {"pass", "not_applicable"} else "blocked"
    return {"decision": decision, "checks": results}


def sha256_file(path):
    """Hash the exact artifact in bounded chunks without extracting it."""
    sha = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print("Usage: release_evidence.py ARTIFACT < release.json")
        return 0 if len(argv) == 2 and argv[1] in ("-h", "--help") else 2
    try:
        # Keep the evidence file size bounded; report paths and contents stay private.
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            raise ValueError("Too large")
        record = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        output = assess(record, sha256_file(argv[1]))
    except (OSError, ValueError, RecursionError):
        print("Invalid release evidence or unreadable artifact.", file=sys.stderr)
        return 2
    print(json.dumps(output, sort_keys=True))
    return 0 if output["decision"] == "ready_for_review" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
