"""Normalize supplied local static-scanner evidence. Never starts a scanner."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys

TOOLS = ("gitleaks", "semgrep", "bandit", "trivy-config", "trivy-fs")
MAX_REPORT = 8 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError("duplicate key")
        row[key] = value
    return row


def objects(value):
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise ValueError("expected object array")
    return value


def trivy_misconfigurations(row):
    """Distinguish failures from passed or exempted checks in Trivy JSON."""
    statuses = {"PASS": 0, "FAIL": 0, "EXCEPTION": 0}
    for check in objects(row.get("Misconfigurations", [])):
        status = check.get("Status")
        if not isinstance(status, str) or status not in statuses:
            raise ValueError("unrecognized Trivy misconfiguration status")
        statuses[status] += 1
    summary = row.get("MisconfSummary")
    if summary is None:
        return statuses
    if not isinstance(summary, dict) or not any(key in summary for key in ("Successes", "Failures", "Exceptions")):
        raise ValueError("invalid Trivy misconfiguration summary")
    for status, key in (("PASS", "Successes"), ("FAIL", "Failures"), ("EXCEPTION", "Exceptions")):
        count = summary.get(key, 0)
        # Trivy can omit passing and exempted rows from detail; a smaller total is inconsistent.
        if type(count) is not int or count < statuses[status]:
            raise ValueError("inconsistent Trivy misconfiguration summary")
        statuses[status] = count
    return statuses


def summarize(tool, report):
    """Count records without exposing paths, findings or scanner messages."""
    if tool == "gitleaks":
        return len(objects(report)), False, None, None, 0
    if not isinstance(report, dict):
        raise ValueError("expected report object")
    if tool in ("semgrep", "bandit"):
        count = len(objects(report["results"]))
        incomplete = bool(objects(report["errors"]))
        if tool == "semgrep":
            scanned = report["paths"]["scanned"]
            if not isinstance(scanned, list) or not all(isinstance(p, str) and p for p in scanned):
                raise ValueError("invalid paths")
            return count, incomplete, len(set(scanned)), "files", 0
        covered = report["metrics"]["_totals"]["loc"]
        if type(covered) is not int or covered < 0:
            raise ValueError("invalid Bandit LOC")
        return count, incomplete, covered, "lines_of_code", 0

    if report.get("SchemaVersion") != 2 or report.get("ArtifactType") not in ("filesystem", "repository"):
        raise ValueError("unexpected Trivy schema or artifact type")
    rows = objects(report.get("Results", []))
    classes = {"config"} if tool == "trivy-config" else {"config", "os-pkgs", "lang-pkgs", "secret", "license"}
    if any(row.get("Class") not in classes or not isinstance(row.get("Target"), str) or not row["Target"] for row in rows):
        raise ValueError("unexpected Trivy result type")
    count = coverage = exceptions = 0
    for row in rows:
        count += sum(len(objects(row[field])) for field in ("Vulnerabilities", "Secrets", "Licenses") if field in row)
        statuses = trivy_misconfigurations(row)
        count += statuses["FAIL"]
        exceptions += statuses["EXCEPTION"]
        # A config row without any evaluated checks does not demonstrate coverage.
        if row["Class"] != "config" or sum(statuses.values()) > 0:
            coverage += 1
    return count, False, coverage, "targets_with_results", exceptions


def git(repo, *args):
    # Ejecuta una consulta Git controlada y devuelve sus bytes de salida.
    return subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-C", str(repo), *args],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20,
    ).stdout


def clean_git_status(repo):
    # Obtiene la revisión y el estado limpio en una sola invocación para Windows lento.
    result = subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-C", str(repo), "status",
         "--porcelain=v2", "--branch", "--untracked-files=all", "--ignore-submodules=none"],
        check=False, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20,
    )
    # Devuelve ausencia de estado cuando Git no pudo responder correctamente.
    if result.returncode != 0:
        return None
    # Decodifica la salida sin permitir que una ruta extraña rompa la validación.
    return result.stdout.decode("utf-8", errors="surrogateescape").splitlines()


def matches_commit(repo, commit):
    # Consulta una sola vez la revisión y el estado del worktree.
    lines = clean_git_status(repo)
    # Rechaza repositorios que no pudieron entregar un estado determinista.
    if lines is None:
        return False
    # Extrae la revisión que Git declara en el encabezado porcelain v2.
    head = next((line[len("# branch.oid "):] for line in lines if line.startswith("# branch.oid ")), None)
    # Exige exactamente el commit declarado y ningún registro de cambios.
    return head == commit and all(line.startswith("#") for line in lines if line)


def scope_receipt(repo, scope, paths):
    if scope == "tracked-tree":
        if paths:
            raise ValueError("unexpected paths")
        return {"kind": scope}
    if not 1 <= len(paths) <= 100 or len(paths) != len(set(paths)):
        raise ValueError("invalid path count")
    tracked = git(repo, "ls-files", "-z").decode("utf-8", errors="surrogateescape").split("\0")
    for path in paths:
        parts = path.split("/")
        if (len(path) > 400 or any(ord(char) < 32 or ord(char) == 127 for char in path)
                or "\\" in path or ":" in path or parts[0].lower() == ".git"
                or any(p in ("", ".", "..") for p in parts)
                or not any(p == path or p.startswith(path + "/") for p in tracked)):
            raise ValueError("not a tracked relative path or directory")
    return {"kind": scope, "count": len(paths), "sha256": digest(json.dumps(sorted(paths)).encode("ascii"))}


def record(args):
    receipt = {"schema": 1, "source": "supplied_local_report", "tool": args.tool,
               "version": args.version, "commit": args.commit, "tool_exit_code": args.exit_code}
    if args.exit_code is None:
        return {**receipt, "state": "NOT_VERIFIED", "reason": "missing_exit_code"}
    if args.exit_code not in (0, 1):
        return {**receipt, "state": "EXECUTION_ERROR", "reason": "scanner_exit_error"}
    if args.report is None:
        return {**receipt, "state": "NOT_VERIFIED", "reason": "missing_report"}
    try:
        if not stat.S_ISREG(args.report.lstat().st_mode):
            raise OSError("report must be a regular file")
        with args.report.open("rb") as stream:
            data = stream.read(MAX_REPORT + 1)
    except OSError:
        return {**receipt, "state": "NOT_VERIFIED", "reason": "unreadable_report"}
    if len(data) > MAX_REPORT:
        return {**receipt, "state": "NOT_VERIFIED", "reason": "report_too_large"}
    receipt["report_sha256"] = digest(data)
    if args.report_sha256 and args.report_sha256 != receipt["report_sha256"]:
        return {**receipt, "state": "NOT_VERIFIED", "reason": "report_digest_mismatch"}
    if not matches_commit(args.repo, args.commit):
        return {**receipt, "state": "NOT_VERIFIED", "reason": "commit_or_worktree_mismatch"}
    receipt["declared_scope"] = scope_receipt(args.repo, args.scope, args.path)
    try:
        report = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)
        count, incomplete, coverage, unit, exceptions = summarize(args.tool, report)
    except (ValueError, KeyError, TypeError, RecursionError):
        return {**receipt, "state": "NOT_VERIFIED", "reason": "unsupported_or_incomplete_report"}
    if not matches_commit(args.repo, args.commit):
        return {**receipt, "state": "NOT_VERIFIED", "reason": "commit_or_worktree_mismatch"}
    receipt.update(finding_count=count, reported_coverage=coverage, coverage_unit=unit)
    if args.tool.startswith("trivy-"):
        receipt["exception_count"] = exceptions
    if incomplete or (args.exit_code == 1 and not count):
        return {**receipt, "state": "EXECUTION_ERROR", "reason": "scanner_errors_or_exit_mismatch"}
    if count:
        return {**receipt, "state": "FINDINGS_REPORTED"}
    if exceptions:
        return {**receipt, "state": "NOT_VERIFIED", "reason": "scanner_reported_exceptions"}
    if coverage in (0, None):
        return {**receipt, "state": "NOT_VERIFIED", "reason": "no_scan_coverage_reported"}
    return {**receipt, "state": "NO_FINDINGS_REPORTED"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--tool", required=True, choices=TOOLS)
    parser.add_argument("--version", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--scope", required=True, choices=("tracked-tree", "selected-paths"))
    parser.add_argument("--path", action="append", default=[])
    parser.add_argument("--report", type=Path)
    parser.add_argument("--report-sha256")
    parser.add_argument("--exit-code", type=int)
    args = parser.parse_args(argv)
    try:
        if (not re.fullmatch(r"v?[0-9]{1,6}\.[0-9]{1,6}(?:\.[0-9]{1,6}){0,2}(?:[-+][A-Za-z0-9.]{1,24})?", args.version)
                or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", args.commit)
                or (args.report_sha256 is not None and not re.fullmatch(r"[a-f0-9]{64}", args.report_sha256))):
            raise ValueError("invalid metadata")
        receipt = record(args)
    except (OSError, ValueError, subprocess.SubprocessError):
        receipt = {"schema": 1, "state": "NOT_VERIFIED", "reason": "invalid_metadata_or_repo"}
    print(json.dumps(receipt, sort_keys=True))
    return {"NO_FINDINGS_REPORTED": 0, "FINDINGS_REPORTED": 1}.get(receipt["state"], 2)


if __name__ == "__main__":
    sys.exit(main())
