"""Plan CI capacity and agent continuity from user-supplied, non-secret metrics."""
import argparse
import json
from pathlib import Path
import sys


def integer(value, low=0, high=1_000_000_000):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"expected integer between {low} and {high}")
    return value


def estimate_ci(jobs, remaining, reserve):
    if remaining is not None:
        integer(remaining)
    integer(reserve)
    if not isinstance(jobs, list):
        raise ValueError("jobs must be an array")
    totals = {"required": 0, "optional": 0}
    unknown = {"required": 0, "optional": 0}
    details = []
    for job in jobs:
        if type(job["required"]) is not bool or not isinstance(job["name"], str):
            raise ValueError("invalid job category or name")
        kind = "required" if job["required"] else "optional"
        copies = integer(job.get("runs", 1), 1)
        raw_samples = job.get("samples_seconds", [])
        if not isinstance(raw_samples, list):
            raise ValueError("samples_seconds must be an array")
        samples = sorted(integer(s, 1) for s in raw_samples)
        fallback = job.get("fallback_seconds")
        if fallback is not None:
            integer(fallback, 1)
        if samples:
            # Nearest-rank p90; a small sample must not erase a larger known estimate.
            seconds = samples[(9 * len(samples) + 9) // 10 - 1]
            source = "p90" if len(samples) >= 5 else "small_sample"
            if len(samples) < 5 and fallback is not None:
                seconds = max(seconds, fallback)
        else:
            seconds, source = fallback, "declared_estimate" if fallback is not None else "unknown"
        # GitHub rounds each execution, so round before multiplying the matrix.
        minutes = ((seconds + 59) // 60) * copies if seconds is not None else None
        if minutes is None:
            unknown[kind] += copies
        else:
            totals[kind] += minutes
        details.append({"name": job["name"], "kind": kind, "runs": copies,
                        "estimated_minutes": minutes, "evidence": source})

    if remaining is None or unknown["required"]:
        status = "verify_before_remote"
    elif totals["required"] > remaining:
        status = "required_exceeds_balance"
    elif totals["required"] + totals["optional"] + reserve > remaining or unknown["optional"]:
        status = "prioritize_required"
    else:
        status = "within_estimate"
    return {"remaining_minutes": remaining, "reserve_minutes": reserve,
            "known_minutes": totals, "unknown_runs": unknown,
            "recommendation": status, "jobs": details}


def estimate_agent(windows):
    known = {name: integer(value, 0, 100) for name, value in windows.items() if value is not None}
    missing = sorted(set(windows) - set(known))
    # Any known exhausted window can interrupt work, even if another is unknown.
    tightest = min(known.values(), default=None)
    if tightest is not None and tightest <= 10:
        recommendation = "checkpoint_now"
    elif tightest is not None and tightest <= 25:
        recommendation = "short_batch_and_checkpoint"
    elif not known or missing:
        recommendation = "unknown_quota_checkpoint_early"
    else:
        recommendation = "bounded_batch"
    return {"lowest_known_percent_remaining": tightest, "unknown_windows": missing,
            "recommendation": recommendation}


def diagnose_observation(observation):
    """Classify a completed job from provider metadata, never execute a retry."""
    provider = observation["provider"]
    if provider not in ("github_actions", "cloudflare_workers_builds"):
        raise ValueError("unsupported provider")
    outcome = observation["conclusion"]
    if outcome not in ("success", "failure", "cancelled", "skipped"):
        raise ValueError("unsupported conclusion")
    steps = observation.get("step_count")
    if steps is not None:
        integer(steps)
    annotation = observation.get("annotation", "")
    if not isinstance(annotation, str):
        raise ValueError("annotation must be text")
    # Match evidence supplied as a provider annotation, not arbitrary job logs.
    # Do not echo it: screenshots/log excerpts can contain sensitive material.
    normalized = " ".join(annotation.lower().split())
    actual = observation.get("runner_seconds")
    forecast = observation.get("planned_minutes")
    if actual is not None:
        integer(actual, 1)
    if forecast is not None:
        integer(forecast, 1)
    stage = observation.get("stage")
    code, next_step = "unverified_failure", "inspect_first_provider_annotation"
    if outcome != "failure":
        code, next_step = "no_failed_job", "no_retry_recommended"
    elif provider == "github_actions" and steps == 0 and (
        "the job was not started" in normalized
        and ("account payments have failed" in normalized or "spending limit needs to be increased" in normalized)
    ):
        code, next_step = "billing_or_budget_block", "verify_billing_and_quota_before_retry"
    elif provider == "cloudflare_workers_builds" and stage == "initializing" and (
        "build took too long and was timed out" in normalized
    ):
        code, next_step = "build_initialization_timeout", "verify_cloudflare_without_rerunning_actions"
    elif provider == "github_actions" and steps is not None and steps > 0:
        code, next_step = "job_started", "identify_first_failed_step_then_verify_locally"

    # Queue/initialization and Cloudflare times are not GitHub runner minutes.
    # Unknown or unstarted jobs have no comparable measured duration.
    minutes = ((actual + 59) // 60
               if provider == "github_actions" and steps and actual is not None
               and outcome != "skipped" else None)
    comparison = minutes - forecast if minutes is not None and forecast is not None else None
    return {"classification": code, "next_step": next_step,
            "observed_runner_minutes": minutes, "delta_vs_planned_minutes": comparison}


def plan(data):
    ci = data.get("ci")
    result = {"ci": None if ci is None else estimate_ci(
        ci["jobs"], ci.get("remaining_minutes"), ci.get("reserve_minutes", 0)),
        "agent": estimate_agent(data.get("agent_windows_percent_remaining", {}))}
    if "ci_observation" in data:
        result["ci_observation"] = diagnose_observation(data["ci_observation"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local JSON snapshot (no secrets)")
    args = parser.parse_args()
    try:
        # Keep parsing local and bounded. No API, subprocess, writes, or CI triggers.
        with args.input.open("rb") as stream:
            raw = stream.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("input exceeds 1 MB")
        result = plan(json.loads(raw))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        parser.exit(2, "Invalid budget snapshot or unreadable input. Check the documented schema.\n")
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
