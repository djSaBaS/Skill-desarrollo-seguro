"""Run the CLI against benign release fixtures, not a real artifact."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid
import zipfile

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
    # Exercise the exact inventory contract expected by the pinned attestation action.
    candidate = Path(work) / "candidate.zip"
    payload = b"benign manifest fixture"
    with zipfile.ZipFile(candidate, "w") as archive:
        archive.writestr("sabas-candidate/.codex-plugin/plugin.json", '{"version":"0.0.0"}')
        archive.writestr("sabas-candidate/MANIFEST.sha256", payload)
    command = [sys.executable, "-B", str(ROOT / "scripts/Create-CandidateInventory.py"), str(candidate)]
    first = subprocess.check_output(command, timeout=10)
    inventory = json.loads(first)
    assert inventory["bomFormat"] == "CycloneDX" and inventory["specVersion"] == "1.6"
    assert uuid.UUID(inventory["serialNumber"]).version == 5
    manifest = next(x for x in inventory["components"] if x["name"] == "MANIFEST.sha256")
    assert manifest["hashes"][0]["content"] == hashlib.sha256(payload).hexdigest()
    assert first == subprocess.check_output(command, timeout=10)
print("RELEASE_EVIDENCE: PASS")
