"""Run the CLI against benign release fixtures, not a real artifact."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(sys.argv[1]).resolve()
TOOL = ROOT / "skills/sabas-release-compliance/scripts/release_evidence.py"
COMMON = ("tests", "static_analysis", "secrets", "dependencies", "licenses", "integrity")
COMMIT = "a" * 40

with tempfile.TemporaryDirectory() as work:
    artifact = Path(work) / "bundle.bin"
    artifact.write_bytes(b"synthetic release fixture")
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()

    def check(**updates):
        row = dict(status="pass", commit=COMMIT, artifact_sha256=digest, evidence_id="ci:fixture")
        return row | updates

    def execute(profile, checks, expected, sha=digest):
        payload = dict(profile=profile, commit=COMMIT, artifact_sha256=sha, checks=checks)
        result = subprocess.run([sys.executable, "-B", str(TOOL), str(artifact)],
                                input=json.dumps(payload).encode(),
                                capture_output=True, check=False, timeout=10)
        assert result.returncode == expected, (result.returncode, result.stderr)
        assert b"ci:fixture" not in result.stdout
        return json.loads(result.stdout)

    common = {k: check() for k in COMMON}
    assert execute("community", common, 0)["decision"] == "ready_for_review"
    assert execute("community", common, 1, sha="0" * 64)["checks"]["artifact"] == "digest_mismatch"
    assert execute("signed", common, 1)["checks"]["provenance"] == "not_verified"
    signed = common | {"sbom": check(), "provenance": check()}
    assert execute("signed", signed, 0)["decision"] == "ready_for_review"
    for row, outcome in ((check(commit="b" * 40), "wrong_artifact"),
                         (check(status="fail"), "fail"),
                         (check(evidence_id=""), "missing_evidence"),
                         (check(status="not_applicable", reason="No reason can exempt a signed profile."), "unjustified_exemption")):
        signed["provenance"] = row
        assert execute("signed", signed, 1)["checks"]["provenance"] == outcome
    common["dependencies"] = check(status="not_applicable", reason="The fixture does not have dependencies.")
    assert execute("community", common, 0)["checks"]["dependencies"] == "not_applicable"
    result = subprocess.run([sys.executable, "-B", str(TOOL), str(artifact)], input=b"invalid-fixture-secret",
                            capture_output=True, check=False, timeout=10)
    assert result.returncode == 2 and b"invalid-fixture-secret" not in result.stderr
print("RELEASE_EVIDENCE: PASS")
