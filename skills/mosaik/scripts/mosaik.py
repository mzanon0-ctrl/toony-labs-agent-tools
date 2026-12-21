"""Verify a complete nine-tile group locally. No reservations or delivery."""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

VERSION = "0.1.0"
ORDER = list(range(9, 0, -1))
SLOT = ("slot_id", "release_id", "utc", "asset_id", "caption_digest")


class Hold(ValueError):
    """Fixed diagnostic. Never include a supplied value in errors."""


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def fields(obj, *keys):
    require(isinstance(obj, dict) and set(obj) == set(keys), "check required and unknown fields")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def read(path):
    require(path.is_file() and not path.is_symlink(), "expected regular file")
    with path.open("rb") as stream:
        raw = stream.read(1048577)
    require(len(raw) <= 1048576, "input exceeds 1 MiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique), hashlib.sha256(raw).hexdigest()


def identity(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,95}", value)


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value)


def verify_asset(root, asset):
    fields(asset, "path", "sha256")
    name = asset["path"]
    require(identity(name) and digest(asset["sha256"]), "invalid media reference")
    path = root / name
    require(not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= 67108864,
            "expected nonempty local media up to 64 MiB")
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            sha.update(chunk)
    require(sha.hexdigest() == asset["sha256"], "media checksum mismatch")
    return sha.hexdigest()


def instant(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value),
            "expected UTC to whole seconds")
    return datetime.fromisoformat(value[:-1]).replace(tzinfo=timezone.utc)


def check_feeds(feeds, config):
    """One channel per bundle. Include adjacent reservations in the UTC window."""
    counts, ids, hashes, releases, assets = Counter(), set(), set(), set(), set()
    last = None
    for slot in sorted(feeds, key=lambda x: instant(x["utc"])):
        fields(slot, *SLOT)
        current = instant(slot["utc"])
        require(identity(slot["slot_id"]) and identity(slot["release_id"])
                and digest(slot["caption_digest"]) and digest(slot["asset_id"]), "invalid slot")
        if last is not None:
            require(current - last >= timedelta(seconds=config["gap_seconds"]), "collision guard")
        last = current
        for group, val in ((ids, slot["slot_id"]), (releases, slot["release_id"]),
                           (hashes, slot["caption_digest"]), (assets, slot["asset_id"])):
            require(val not in group, "duplicate slot, release, copy or media")
            group.add(val)
        day = current.date().isoformat()
        counts[day] += 1
        require(counts[day] <= config["daily_limit"], "daily cap")
    return dict(counts)


def plan_group(bundle, config, root):
    fields(config, "gap_seconds", "daily_limit")
    require(type(config["gap_seconds"]) is int and 3600 <= config["gap_seconds"] <= 86400
            and type(config["daily_limit"]) is int and 1 <= config["daily_limit"] <= 3,
            "check cap and spacing")
    fields(bundle, "composition_id", "execution_enabled", "visual_verified", "master", "tiles", "existing")
    require(identity(bundle["composition_id"]) and bundle["execution_enabled"] is False,
            "require an offline composition")
    master = verify_asset(root, bundle["master"])
    tiles, existing = bundle["tiles"], bundle["existing"]
    require(isinstance(tiles, list) and len(tiles) == 9 and isinstance(existing, list),
            "require nine tiles and the existing queue snapshot")
    for row in existing:
        fields(row, *SLOT)
    planned = []
    for t in tiles:
        fields(t, "slot_id", "release_id", "utc", "asset", "caption", "caption_sha256", "alt_text",
               "standalone_value_verified", "native_id", "row", "column", "visual_index", "transmission_index")
        require(all(type(t[k]) is int and 1 <= t[k] <= n for k, n in (
            ("row", 3), ("column", 3), ("visual_index", 9), ("transmission_index", 9))),
            "invalid position")
        require((t["row"] - 1) * 3 + t["column"] == t["visual_index"] == ORDER[t["transmission_index"] - 1],
                "check row-major geometry and reverse order")
        require(t["native_id"] is None and t["standalone_value_verified"] is True,
                "review tile eligibility and prior delivery")
        for value in (t["alt_text"], t["caption"]):
            require(isinstance(value, str) and value.strip() and
                    all(c == "\n" or unicodedata.category(c)[0] != "C" for c in value),
                    "review caption and alternative text")
        asset_id = verify_asset(root, t["asset"])
        require(master != asset_id and hashlib.sha256(t["caption"].encode("utf-8")).hexdigest()
                == t["caption_sha256"], "master reused or copy changed")
        planned.append(dict(slot_id=t["slot_id"], release_id=t["release_id"], utc=t["utc"],
                            caption_digest=t["caption_sha256"], asset_id=asset_id))
    tiles_by_time = sorted(tiles, key=lambda t: instant(t["utc"]))
    require([t["visual_index"] for t in tiles_by_time] == ORDER, "require complete reverse-order group")
    counts = check_feeds(existing + planned, config)
    require(not any(instant(tiles_by_time[0]["utc"]) < instant(x["utc"]) < instant(tiles_by_time[-1]["utc"])
                    for x in existing), "intervening feed entry")
    require(bundle["visual_verified"] is True, "newest-first three-column ordering unverified")
    return dict(status="PRIVATE_GROUP_PLAN_ONLY", planned_ids=[t["slot_id"] for t in tiles_by_time],
                transmission_order=ORDER, daily_counts=counts, master_sha256=master,
                reservation="HOLD_OWNER_ATOMIC_GROUP_SUPPORT_REQUIRED")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=["plan"])
    parser.add_argument("grid", type=Path)
    parser.add_argument("--config", type=Path,
                        default=Path(__file__).resolve().parents[1] / "config.example.json")
    parser.add_argument("--dry-run", action="store_true", help="explicit offline mode (always active)")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()
    response = dict(version=VERSION, dry_run=True, native_ids=[], submitted=False,
                    status="KEEP_COMPLETE_MASTER")
    try:
        bundle, fingerprint = read(args.grid)
        config, cfg = read(args.config)
        response.update(input_sha256=fingerprint, config_sha256=cfg)
        response.update(plan_group(bundle, config, args.grid.resolve().parent))
    except Hold as exc:
        response["reason"] = str(exc)
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        response["reason"] = "unreadable or malformed input"
    print(json.dumps(response, ensure_ascii=True, allow_nan=False))
    return 0 if response["status"] == "PRIVATE_GROUP_PLAN_ONLY" else 2


if __name__ == "__main__":
    sys.exit(main())
