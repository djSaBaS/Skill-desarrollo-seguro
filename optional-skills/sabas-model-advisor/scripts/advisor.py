"""Read-only, offline advice. No provider calls, spend, hooks or model changes."""

import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
POLICIES = {"ECO", "BALANCED", "PERFORMANCE", "DISABLED"}
MAX_INPUT = 256_000


def integer(value, low, high):
    """Treat booleans and non-finite numeric values as missing evidence."""
    return type(value) is int and low <= value <= high


def label(value):
    """Keep control characters and free-form prompt text out of recommendations."""
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._:()/+@-]{0,99}", value)


def capabilities(value):
    """Return a set only for a bounded, typed capability list."""
    if not isinstance(value, list) or len(value) > 32 or not all(label(x) for x in value):
        return None
    return set(value)


def recent(reviewed, max_age):
    """Dates in the future or older than the configured maximum are not evidence."""
    if not isinstance(reviewed, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", reviewed):
        return False
    try:
        return 0 <= (date.today() - date.fromisoformat(reviewed)).days <= max_age
    except ValueError:
        return False


def evidence(model, assistant):
    """Only live measurements supplied by the operator are eligible."""
    return (isinstance(model, dict) and model.get("assistant") == assistant
            and label(model.get("name")) and label(model.get("effort"))
            and type(model.get("available")) is bool and type(model.get("fits")) is bool
            and integer(model.get("capacity"), 1, 5) and integer(model.get("cost"), 0, 100)
            and capabilities(model.get("capabilities")) is not None)


def advise(task, current, candidates, policy="BALANCED", threshold=2,
           override=False, reviewed=None, max_age=90):
    """Compare evidence using one assistant and a single operator-defined scale."""
    if not isinstance(policy, str) or policy not in POLICIES or not integer(threshold, 1, 100):
        raise ValueError("Invalid policy or threshold")
    if type(override) is not bool or not integer(max_age, 1, 365):
        raise ValueError("Invalid override or maximum age")
    if not isinstance(task, dict) or not integer(task.get("level"), 1, 5):
        raise ValueError("Invalid task complexity")
    required = capabilities(task.get("capabilities", []))
    critical = task.get("critical", False)
    if type(critical) is not bool or required is None or not isinstance(candidates, list) or len(candidates) > 100:
        raise ValueError("Invalid task or candidate list")
    if policy == "DISABLED" or override:
        return {"action": "continue", "reason": "opt_out"}
    if not recent(reviewed, max_age):
        return {"action": "uncertain", "reason": "inventory_not_recent"}
    assistant = current.get("assistant") if isinstance(current, dict) else None
    if not label(assistant) or not evidence(current, assistant):
        return {"action": "uncertain", "reason": "current_configuration_unknown"}

    level = max(task["level"], 4 if critical else 1)

    def suitable(model):
        return (model["available"] and model["fits"] and model["capacity"] >= level
                and required <= set(model["capabilities"]))

    # Missing catalog values do not crash ranking or turn into zero cost/capacity.
    eligible = [m for m in candidates if evidence(m, assistant) and suitable(m)
                and (m["name"], m["effort"]) != (current["name"], current["effort"])]
    current_ok = suitable(current)
    if not eligible:
        return {"action": "continue" if current_ok else "uncertain",
                "reason": "no_confirmed_alternative"}
    if policy == "PERFORMANCE":
        best = min(eligible, key=lambda m: (-m["capacity"], m["cost"], m["name"], m["effort"]))
    else:
        best = min(eligible, key=lambda m: (m["cost"], -m["capacity"], m["name"], m["effort"]))
    reason = None
    if not current_ok:
        reason = "insufficient_current_configuration"
    elif policy == "PERFORMANCE" and best["capacity"] - current["capacity"] >= threshold:
        reason = "quality"
    elif policy != "PERFORMANCE" and current["cost"] - best["cost"] >= (1 if policy == "ECO" else threshold):
        reason = "efficiency"
    if reason is None:
        return {"action": "continue", "reason": "adequate"}

    # Output only the narrow, validated identity; ignore unrelated input fields.
    return {"action": "suggest_switch", "reason": reason,
            "recommended": {k: best[k] for k in ("assistant", "name", "effort")}}


def unique_object(pairs):
    """Reject duplicate keys rather than silently accepting conflicting policy."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key")
        result[key] = value
    return result


def reject_constant(_value):
    """JSON snapshots cannot contain NaN or Infinity."""
    raise ValueError("Invalid JSON number")


def read_object(stream):
    raw = stream.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError("Input too large")
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                        parse_constant=reject_constant)
    if not isinstance(result, dict):
        raise ValueError("Expected object")
    return result


def evaluate(snapshot, config):
    """Use optional category floors; catalog and picker evidence stay separate."""
    task = snapshot.get("task")
    if not isinstance(task, dict):
        raise ValueError("Invalid task")
    task = task.copy()
    if "category" in task:
        floors = json.loads((ROOT / "tasks.json").read_text(encoding="utf-8"))["minimum"]
        category = task["category"]
        if not isinstance(category, str) or category not in floors or not integer(task.get("level"), 1, 5):
            raise ValueError("Invalid task category or complexity")
        task["level"] = max(task["level"], floors[category])
    return advise(task, snapshot.get("current"), snapshot.get("candidates", []),
                  policy=snapshot.get("policy", config["policy"]),
                  threshold=config["threshold"], override=snapshot.get("override", False),
                  reviewed=snapshot.get("reviewed"), max_age=config["max_catalog_age_days"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", metavar="JSON", help="Bundled reference catalog, e.g. codex (not picker evidence)")
    args = parser.parse_args()
    try:
        if args.inventory is not None:
            # Strict slug allowlist prevents turning a provider name into a file path.
            if not re.fullmatch(r"[a-z0-9-]{1,32}", args.inventory):
                raise ValueError("Unknown provider")
            with (ROOT / "providers" / (args.inventory + ".json")).open("rb") as source:
                reference = read_object(source)
            if reference.get("assistant") != args.inventory:
                raise ValueError("Catalog mismatch")
            output = {"status": "reference_only", "catalog": reference}
        else:
            with (ROOT / "config.json").open("rb") as source:
                config = read_object(source)
            output = evaluate(read_object(sys.stdin.buffer), config)
    except (OSError, KeyError, ValueError, RecursionError):
        # Never echo the input; it may contain private picker or account data.
        print("Invalid advisor input or reference catalog.", file=sys.stderr)
        return 2
    print(json.dumps(output, sort_keys=True, ensure_ascii=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
