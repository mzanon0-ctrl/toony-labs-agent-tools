"""Compare direct video identities, recorded translations and paginated upload references."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


VERSION = "0.1.0"


def require(ok):
    if not ok:
        raise ValueError("invalid input")


def record(obj, names):
    require(type(obj) is dict and obj.keys() == set(names.split()))


def label(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", value))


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


def language(code):
    require(type(code) is str and re.fullmatch(r"[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*", code))
    return code.lower()


def editions(video):
    record(video, "id owner default title description localizations")
    require(type(video["localizations"]) is dict)
    rows = {}
    conflicts = []
    for code, text in video["localizations"].items():
        locale = language(code)
        require(locale not in rows)
        record(text, "title description")
        rows[locale] = text
    source = {key: video[key] for key in ("title", "description")}
    for text in [source, *rows.values()]:
        require(all(type(value) is str for value in text.values()))
    if video["default"] is not None:
        default = language(video["default"])
        if default in rows and rows[default] != source:
            conflicts.append(default)
        rows[default] = source
    return rows, conflicts


def evaluate(cfg, data):
    record(cfg, "owner languages")
    label(cfg["owner"])
    require(type(cfg["languages"]) is list and 0 < len(cfg["languages"]) <= 64)
    languages = [language(x) for x in cfg["languages"]]
    require(len(set(languages)) == len(languages))
    record(data, "owner videos pages")
    require(data["owner"] == cfg["owner"])
    require(type(data["videos"]) is list and data["videos"] and type(data["pages"]) is list)
    table, conflicts = {}, {}
    complete = 0
    for video in data["videos"]:
        rows, mismatch = editions(video)
        vid = video["id"]
        label(vid)
        require(video["owner"] == data["owner"] and vid not in table)
        if mismatch:
            conflicts[vid] = mismatch
        statuses = {}
        for target in languages:
            # Base targets accept regional variants. Script and regional targets are exact.
            group = [v for k, v in rows.items() if k == target or
                     ("-" not in target and k.split("-")[0] == target)]
            if any(all(field.strip() for field in pair.values()) for pair in group):
                statuses[target] = "present"
                complete += 1
            else:
                statuses[target] = "incomplete" if group else "unknown"
        table[vid] = statuses

    seen_items, seen_videos, repeated = {}, set(), []
    count = 0
    for index, page in enumerate(data["pages"], 1):
        require(type(page) is list)
        for offset, row in enumerate(page, 1):
            record(row, "owner item_id video_id")
            require(row["owner"] == cfg["owner"])
            item, vid = row["item_id"], row["video_id"]
            label(item)
            label(vid)
            require(seen_items.get(item, vid) == vid)
            if vid in seen_videos:
                repeated.append(dict(page=index, row=offset, video_id=vid,
                                     repeated_item=item in seen_items))
            seen_videos.add(vid)
            seen_items[item] = vid
            count += 1
    missing = sorted(table.keys() - seen_videos)
    extra = sorted(seen_videos - table.keys())
    issues = bool(missing or extra or repeated or conflicts)
    return dict(status="RECONCILE" if issues else "MATCH", direct_count=len(table),
                feed_rows=count, distinct_feed_videos=len(seen_videos),
                repeat_rows=len(repeated), occurrences=repeated, missing_from_feed=missing,
                feed_only=extra, complete_editions=complete, cells=len(languages) * len(table),
                default_conflicts=conflicts, coverage=table)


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
