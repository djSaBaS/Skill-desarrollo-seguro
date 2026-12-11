"""Summarize private release evidence and debt without granting a release approval."""

import argparse
from datetime import date
import json
from pathlib import Path
import re
import stat
import sys

STATES = ("PASS", "FAIL", "NOT_VERIFIED", "NOT_APPLICABLE")
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
COMMIT = re.compile(r"[a-f0-9]{40}|[a-f0-9]{64}")
LIMIT = 1024 * 1024


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def load(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("input too large")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def token(value):
    if not isinstance(value, str) or not TOKEN.fullmatch(value):
        raise ValueError("expected an opaque identifier")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("expected YYYY-MM-DD date")
    return date.fromisoformat(value)


def rows(data, cap=500):
    if not isinstance(data, list) or not 1 <= len(data) <= cap or not all(isinstance(item, dict) for item in data):
        raise ValueError("invalid row list")
    return data


def snapshot(entry):
    revision = entry.get("commit")
    if not isinstance(revision, str) or not COMMIT.fullmatch(revision):
        raise ValueError("invalid commit")
    scope = token(entry.get("scope"))
    catalog = token(entry.get("catalog"))
    reviewed = day(entry.get("date"))
    counts = dict.fromkeys(STATES, 0)
    controls, applicable, blocking_controls, blockers = set(), set(), set(), []
    for row in rows(entry.get("controls")):
        ident = token(row.get("id"))
        state = row.get("state")
        blocking = row.get("blocking")
        if ident in controls or state not in STATES or type(blocking) is not bool:
            raise ValueError("invalid or duplicate control")
        controls.add(ident)
        counts[state] += 1
        if state in ("PASS", "FAIL", "NOT_APPLICABLE"):
            token(row.get("evidence"))
        if state != "NOT_APPLICABLE":
            applicable.add(ident)
        if blocking:
            blocking_controls.add(ident)
            if state in ("FAIL", "NOT_VERIFIED"):
                blockers.append(ident)
    comparable = (scope, catalog, frozenset(controls), frozenset(applicable), frozenset(blocking_controls))
    return comparable, {
        "commit": revision, "date": reviewed.isoformat(), "scope": scope, "catalog": catalog,
        "applicable": len(applicable), "verified": counts["PASS"] + counts["FAIL"],
        "counts": counts, "blocking_unresolved": sorted(blockers),
    }


def debt_status(data, today):
    if not isinstance(data, list) or len(data) > 500:
        raise ValueError("invalid debt list")
    seen, groups = set(), {"open": [], "active_exceptions": [], "expired_exceptions": [], "closed": []}
    for entry in data:
        if not isinstance(entry, dict):
            raise ValueError("invalid debt row")
        ident = token(entry.get("id"))
        if ident in seen:
            raise ValueError("duplicate debt ID")
        seen.add(ident)
        token(entry.get("owner"))
        token(entry.get("evidence"))
        if type(entry.get("blocking")) is not bool:
            raise ValueError("blocking must be boolean")
        state = entry.get("state")
        if state == "closed":
            token(entry.get("closure_evidence"))
        elif state == "exception":
            if entry["blocking"]:
                raise ValueError("an exception cannot waive a blocking control")
            token(entry.get("approval_ref"))
            # Keep scope referential and validate the rationale without emitting it.
            token(entry.get("scope"))
            reason = entry.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                raise ValueError("an exception requires a reason")
            severity = entry.get("severity")
            if not isinstance(severity, str) or severity.lower() not in ("critical", "high", "medium", "low"):
                raise ValueError("invalid exception severity")
            accepted = day(entry.get("accepted_on"))
            due = day(entry.get("expires_on"))
            if accepted > today or not 1 <= (due - accepted).days <= 90:
                raise ValueError("invalid exception dates")
            # Expiry takes effect on the recorded date.
            state = "expired_exceptions" if due <= today else "active_exceptions"
        elif state != "open":
            raise ValueError("unknown debt state")
        groups[state].append(ident)
    return {key: sorted(ids) for key, ids in groups.items()}


def build(history, debt, today):
    comparable = None
    previous = None
    seen = set()
    snapshots = []
    for item in rows(history, cap=100):
        key, record = snapshot(item)
        receipt_key = (record["scope"], record["catalog"], record["commit"])
        if receipt_key in seen or day(record["date"]) > today or (previous and record["date"] < previous["date"]):
            raise ValueError("duplicate, future or out-of-order snapshot")
        seen.add(receipt_key)
        same = comparable == key and previous is not None
        record["comparable_to_previous"] = same
        if same:
            record["verified_delta"] = record["verified"] - previous["verified"]
        snapshots.append(record)
        comparable, previous = key, record
    return {"schema": 1, "as_of": today.isoformat(), "snapshots": snapshots,
            "debt": debt_status(debt, today), "release_approval": "NOT_GRANTED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", required=True, type=Path)
    parser.add_argument("--debt", required=True, type=Path)
    parser.add_argument("--as-of", required=True, help="Explicit review date (YYYY-MM-DD)")
    args = parser.parse_args()
    try:
        result = build(load(args.history), load(args.debt), day(args.as_of))
    except (OSError, ValueError, TypeError, RecursionError):
        print(json.dumps({"state": "NOT_VERIFIED", "reason": "invalid_input", "release_approval": "NOT_GRANTED"}))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
