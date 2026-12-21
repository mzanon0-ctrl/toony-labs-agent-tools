"""Check an editorial schedule for DST ambiguity, duplicate identities and local limits."""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo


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


def wall(value, zone):
    require(type(value) is str and
            re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", value))
    naive = datetime.fromisoformat(value)
    candidates = {naive.replace(tzinfo=zone, fold=f).astimezone(timezone.utc) for f in (0, 1)}
    valid = [t for t in candidates if t.astimezone(zone).replace(tzinfo=None) == naive]
    return valid[0] if len(valid) == 1 else None


def evaluate(cfg, data):
    record(cfg, "zone gap_minutes day_cap")
    limit(cfg["gap_minutes"], 1440)
    limit(cfg["day_cap"], 1440)
    require(type(cfg["zone"]) is str and
            re.fullmatch(r"[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*", cfg["zone"]))
    zone = ZoneInfo(cfg["zone"])
    record(data, "slots")
    require(type(data["slots"]) is list and data["slots"])
    counts = Counter()
    seen, issues, timeline = set(), [], []
    for row in data["slots"]:
        record(row, "channel slot_id release_id caption_id asset_id local")
        channel = row["channel"]
        label(channel)
        for key in ("slot_id", "release_id", "caption_id", "asset_id"):
            if key == "asset_id" and row[key] is None:
                continue
            label(row[key])
            marker = (channel, key, row[key])
            if marker in seen:
                issues.append(dict(channel=channel, slot=row["slot_id"], reason="DUPLICATE_" + key.upper()))
            seen.add(marker)
        instant = wall(row["local"], zone)
        if instant is None:
            issues.append(dict(channel=channel, slot=row["slot_id"], reason="UNRESOLVED_LOCAL_TIME"))
            continue
        timeline.append((instant, channel, row["slot_id"], row["local"]))
    last, gaps, rows = {}, [], []
    for instant, channel, slot, local in sorted(timeline):
        if channel in last:
            gap = int((instant - last[channel]).total_seconds())
            gaps.append(gap)
            if gap < 60 * cfg["gap_minutes"]:
                issues.append(dict(channel=channel, slot=slot, reason="RESERVED_HOUR"))
        last[channel] = instant
        counts[channel, local[:10]] += 1
        if counts[channel, local[:10]] > cfg["day_cap"]:
            issues.append(dict(channel=channel, slot=slot, reason="DAY_FULL"))
        rows.append(dict(channel=channel, slot=slot, local=local,
                         utc=instant.isoformat().replace("+00:00", "Z")))
    return dict(status="HOLD" if issues else "CLEAR", slots=len(data["slots"]),
                minimum_gap_minutes=min(gaps) / 60 if gaps else None,
                issues=issues, timeline=rows, zone=cfg["zone"])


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
