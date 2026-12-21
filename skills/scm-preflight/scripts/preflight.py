"""Check one proposed text release against a supplied queue and local reservations."""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path


VERSION = "0.1.0"


def require(ok):
    if not ok:
        raise ValueError("invalid input")


def record(obj, names):
    require(type(obj) is dict and obj.keys() == set(names.split()))


def label(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", value))


def limit(value, ceiling):
    require(type(value) is int and 1 <= value <= ceiling)


def unique_pairs(items):
    result = dict(items)
    require(len(items) == len(result))
    return result


def read(path):
    if not path.is_file():
        raise ValueError("expected regular file")
    with path.open("rb") as stream:
        raw = stream.read(8388609)
    require(len(raw) <= 8388608)
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    # Reject NaN, infinity and unpaired surrogate escapes even in nested fields.
    json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
    return data, hashlib.sha256(raw).hexdigest()


def utc(value):
    require(isinstance(value, str) and
            re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value))
    return datetime.fromisoformat(value[:-1] + "+00:00")


def digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def caption(value):
    require(type(value) is str and 0 < len(value) <= 10000 and value.strip())
    require(any(unicodedata.category(c)[0] in "LNPS" for c in value))
    return digest(value.strip())


def evaluate(cfg, data):
    record(cfg, "target min_lead_minutes max_lead_days gap_minutes max_age_minutes")
    label(cfg["target"])
    for key in ("min_lead_minutes", "gap_minutes", "max_age_minutes"):
        limit(cfg[key], 1440)
    limit(cfg["max_lead_days"], 365)
    record(data, "target as_of observed_at scheduled_complete published_complete "
                 "candidate scheduled published ledger")
    label(data["target"])
    require(cfg["target"] == data["target"])
    now, observed = utc(data["as_of"]), utc(data["observed_at"])
    require(type(data["scheduled_complete"]) is type(data["published_complete"]) is bool)
    for key in ("scheduled", "published", "ledger"):
        require(type(data[key]) is list)
    job = data["candidate"]
    record(job, "release_id message publish_at approval_ref queue_review_ref")
    for key in ("release_id", "approval_ref", "queue_review_ref"):
        label(job[key])
    at = utc(job["publish_at"])
    message_sha = caption(job["message"])
    reasons = set()
    if not (data["scheduled_complete"] and data["published_complete"]):
        reasons.add("INCOMPLETE_INVENTORY")
    if not 0 <= (now - observed).total_seconds() <= 60 * cfg["max_age_minutes"]:
        reasons.add("STALE_OR_FUTURE_OBSERVATION")
    if not 60 * cfg["min_lead_minutes"] <= (at - now).total_seconds() <= 86400 * cfg["max_lead_days"]:
        reasons.add("OUTSIDE_WINDOW")
    if re.search(r"://|www\.|\b[\w-]+(?:\.[\w-]+)+\b", job["message"], re.I):
        reasons.add("LINK_REVIEW")

    seen_ids = set()
    for collection in ("scheduled", "published"):
        for row in data[collection]:
            record(row, "id message publish_at" if collection == "scheduled" else "id message")
            label(row["id"])
            if row["id"] in seen_ids:
                reasons.add("REPEATED_NATIVE_ID")
            seen_ids.add(row["id"])
            if caption(row["message"]) == message_sha:
                reasons.add("DUPLICATE_CAPTION")
            if collection == "scheduled":
                if abs((at - utc(row["publish_at"])).total_seconds()) < 60 * cfg["gap_minutes"]:
                    reasons.add("SLOT_CONFLICT")

    reserved = set()
    for row in data["ledger"]:
        record(row, "release_id message_digest state publish_at")
        label(row["release_id"])
        require(isinstance(row["message_digest"], str) and
                re.fullmatch(r"[a-f0-9]{64}", row["message_digest"]))
        label(row["state"])
        if row["state"] not in ("VERIFIED", "IMPORTED_UI"):
            reasons.add("UNRESOLVED_RESERVATION")
        if row["release_id"] in reserved:
            reasons.add("LEDGER_CONFLICT")
        reserved.add(row["release_id"])
        if row["release_id"] == job["release_id"] or row["message_digest"] == message_sha:
            reasons.add("ALREADY_RESERVED")
        if abs((at - utc(row["publish_at"])).total_seconds()) < 60 * cfg["gap_minutes"]:
            reasons.add("RESERVED_SLOT")
    return dict(status="HOLD" if reasons else "REVIEW", reasons=sorted(reasons),
                scheduled_utc=job["publish_at"], message_digest=message_sha,
                proposal_sha256=digest({"target": data["target"], "candidate": job}),
                write_authorized=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--config", type=Path, required=True, help="Local JSON policy")
    parser.add_argument("--dry-run", action="store_true", required=True,
                        help="Evaluate only. No account access or publishing.")
    parser.add_argument("input", type=Path, help="Local JSON observations")
    args = parser.parse_args()
    try:
        cfg, cfg_sha = read(args.config)
        data, input_sha = read(args.input)
        result = evaluate(cfg, data)
        result.update(version=VERSION, dry_run=True, config_sha256=cfg_sha, input_sha256=input_sha)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 1 if result["status"] == "HOLD" else 0
    except (ValueError, KeyError, TypeError, OSError, OverflowError, RecursionError):
        print('{"error":"INVALID_INPUT","dry_run":true}', file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
