"""Audit one frozen edition. Pure local read, no registry mutations."""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

VERSION = "0.1.0"
ROLES = ("series", "subject", "context", "entity")


class Hold(ValueError):
    """Fixed diagnostic. Never include a supplied value in errors."""


def require(condition, reason):
    if not condition:
        raise Hold(reason)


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


def fields(obj, *keys):
    require(isinstance(obj, dict) and set(obj) == set(keys), "check required and unknown fields")


def text(value):
    return (isinstance(value, str) and 0 < len(value) <= 256 and value == value.strip()
            and all(unicodedata.category(c)[0] != "C" for c in value))


def norm(value):
    return unicodedata.normalize("NFC", value).casefold().strip().removeprefix("#")


def validate_tag(tag):
    require(text(tag) and tag.startswith("#") and 2 <= len(tag) <= 50 and tag[1].isalpha()
            and all(unicodedata.category(c)[0] in "LMN" for c in tag[1:]),
            "invalid localized hashtag")


def links(wheel, candidate, routes, locales):
    """Resolve the four roles in publication order from a signed-off input slice."""
    fields(wheel, "schema", "revision", "topics", "articles")
    fields(candidate, "id", "locale", "proof")
    fields(candidate["proof"], "dialwheel_revision", "topic_ids")
    oid, lang, proof = candidate["id"], candidate["locale"], candidate["proof"]
    require(wheel["schema"] == "toony.dialwheel/1" and text(oid), "invalid registry or article")
    require(lang in locales, "unconfigured edition")
    require(type(wheel["revision"]) is int and wheel["revision"] > 0
            and type(proof["dialwheel_revision"]) is int
            and proof["dialwheel_revision"] == wheel["revision"], "registry revision changed")
    fields(wheel["articles"], oid)
    fields(wheel["articles"][oid], "roles")
    targets = wheel["articles"][oid]["roles"]
    fields(targets, *ROLES)
    ids = [targets[role] for role in ROLES]
    require(all(text(t) for t in ids) and len(set(ids)) == 4 and proof["topic_ids"] == ids,
            "assignment changed or repeated")
    fields(wheel["topics"], *ids)
    fields(routes, *ids)
    result = {}
    seen = {lang_id: set() for lang_id in locales}
    for role, target in zip(ROLES, ids):
        topic = wheel["topics"][target]
        fields(topic, "hashtags", "labels", "hashtag")
        fields(topic["hashtags"], *locales)
        fields(topic["labels"], *locales)
        require(topic["hashtags"]["en"] == topic["hashtag"], "default hashtag changed")
        for code in locales:
            tag = topic["hashtags"][code]
            validate_tag(tag)
            require(text(topic["labels"][code]), "invalid localized label")
            require(norm(tag) not in seen[code], "duplicate localized hashtag")
            seen[code].add(norm(tag))
        route = routes[target]
        fields(route, "href", "label")
        href, label = route["href"], route["label"]
        require(text(href) and href.startswith("/" + lang.lower() + "/")
                and re.fullmatch(r"/(?:[a-zA-Z0-9_~-]+/)+", href)
                and label == topic["labels"][lang], "route or label mismatch")
        result[role] = dict(id=target, href=href, label=label, hashtag=topic["hashtags"][lang])
    require(len({t["href"] for t in result.values()}) == 4, "duplicate topic route")
    return result


def audit(data, config):
    fields(config, "locales")
    locales = config["locales"]
    require(isinstance(locales, list) and "en" in locales and
            all(text(x) and re.fullmatch(r"[a-z]{2,3}(?:-[a-zA-Z0-9]{2,8})*", x)
                for x in locales) and len({x.lower() for x in locales}) == len(locales),
            "invalid locale list")
    fields(data, "registry", "candidate", "routes", "observed_terms")
    resolved = links(data["registry"], data["candidate"], data["routes"], locales)
    terms = data["observed_terms"]
    require(isinstance(terms, list) and len(terms) <= 25, "use at most 25 aggregate hashtag terms")
    for term in terms:
        require(text(term), "invalid observed term")
        validate_tag("#" + term.removeprefix("#"))
    index = {norm(term) for term in terms}
    require(len(index) == len(terms), "duplicate normalized term")
    for topic in resolved.values():
        topic["observation"] = "SEEN" if norm(topic["hashtag"]) in index else "UNKNOWN"
    return dict(status="VERIFIED", article=data["candidate"]["id"], locale=data["candidate"]["locale"],
                revision=data["registry"]["revision"], topics=resolved,
                tags=[t["hashtag"] for t in resolved.values()],
                matched_terms=sum(t["observation"] == "SEEN" for t in resolved.values()),
                attributed_to_edition=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=["audit"])
    parser.add_argument("edition", type=Path)
    parser.add_argument("--config", type=Path,
                        default=Path(__file__).resolve().parents[1] / "config.example.json")
    parser.add_argument("--dry-run", action="store_true", help="explicit offline mode (always active)")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()
    try:
        data, fingerprint = read(args.edition)
        config, cfg = read(args.config)
        result = audit(data, config)
        result.update(input_sha256=fingerprint, config_sha256=cfg)
    except Hold as exc:
        result = dict(status="HOLD", reason=str(exc))
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        result = dict(status="HOLD", reason="unreadable or malformed input")
    result.update(version=VERSION, dry_run=True, registry_updates=0, release_authority=False)
    print(json.dumps(result, ensure_ascii=True, allow_nan=False))
    return 0 if result["status"] == "VERIFIED" else 2


if __name__ == "__main__":
    sys.exit(main())
