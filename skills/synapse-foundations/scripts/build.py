#!/usr/bin/env python3
"""Build a small, file-backed, multilingual publication entirely offline."""
import argparse
from datetime import date
import errno
from hashlib import sha256
from html import escape
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
import tempfile
from urllib.parse import urlsplit


HERE = Path(__file__).resolve().parent
VERSION = "1.0.0"
SOURCE_FORMAT = "synapse-foundations/source/v1"
KEY = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
VERSION_KEY = re.compile(r"\d+\.\d+\.\d+\Z")
TYPES = {"article", "topic", "tutorial", "product"}
MODULES = {"content", "related", "house_offer", "provenance"}
INVERSE = {"related_topic": "topic_for", "explains": "explained_by", "commercial_offer": "offered_with"}
ALLOWED_TARGET = {"related_topic": {"topic"}, "explains": TYPES, "commercial_offer": {"product"}}
TEXT = {
    "en": {
        "skip": "Skip to content", "nav": "In this section", "languages": "Language editions",
        "related": "Related reading", "empty": "There are no related reading notes for this entry yet.",
        "promotion": "House promotion", "disclosure": "This template is published by the owner of this site.",
        "used_in": "Guides featuring this template", "source": "Source and version",
        "record": "Public edition manifest (JSON)", "source_file": "Read the source note (JSON)",
        "download": "Download the blank card (plain text)", "updated": "Edition date",
        "fallback": "Available in English", "fallback_de": "Available in German", "edition": "Edition",
        "language_name": "English", "article": "Article", "topic": "Topic", "tutorial": "Tutorial", "product": "Template",
        "corrections": "Correction history",
    },
    "de": {
        "skip": "Zum Inhalt", "nav": "In diesem Bereich", "languages": "Sprachausgaben",
        "related": "Weiterlesen", "empty": "Zu diesem Eintrag gibt es noch keine weiterführenden Beiträge.",
        "promotion": "Eigenwerbung", "disclosure": "Diese Vorlage stammt vom Herausgeber dieser Website.",
        "used_in": "Anleitungen mit dieser Vorlage", "source": "Quelle und Version",
        "record": "Öffentliches Ausgabenmanifest (JSON)", "source_file": "Quellennachweis lesen (JSON)",
        "download": "Leere Karte als Textdatei herunterladen", "updated": "Stand",
        "fallback": "Auf Englisch verfügbar", "fallback_de": "Auf Deutsch verfügbar", "edition": "Ausgabe",
        "language_name": "Deutsch", "article": "Beitrag", "topic": "Thema", "tutorial": "Anleitung", "product": "Vorlage",
        "corrections": "Korrekturen",
    },
}


class BuildError(ValueError):
    """An invalid authoring input or output destination."""


def require(condition, message):
    if not condition:
        raise BuildError(message)


def object_keys(value, required, label, optional=()):
    require(isinstance(value, dict), f"{label} must be an object")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    require(not missing and not extra, f"{label} fields: missing {sorted(missing)}, unexpected {sorted(extra)}")


def string(value, label, pattern=None):
    require(isinstance(value, str) and value.strip() and len(value) <= 4000, f"invalid {label}")
    if pattern:
        require(pattern.fullmatch(value), f"invalid {label}: {value!r}")
    return value


def bounded_text(path, limit):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= limit, f"missing or invalid file: {path.name}")
    return path.read_text(encoding="utf-8")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate object field: {key}")
        result[key] = value
    return result


def dumps(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def localized(obj, locales, label):
    object_keys(obj, locales, label)
    for locale, value in obj.items():
        string(value, f"{label}.{locale}")


def body_text(source, name):
    string(name, "body")
    path = PurePosixPath(name)
    require(re.fullmatch(r"bodies/[a-z0-9][a-z0-9.-]*\.md", name), f"body must be a Markdown file in bodies/: {name!r}")
    directory = source / "bodies"
    require(not directory.is_symlink(), "symbolic link in source body directory")
    return bounded_text(source.joinpath(*path.parts), 65536)


def markup(body):
    """A deliberate Markdown subset: paragraphs, ## headings and - lists. Escape all author text."""
    blocks, paragraph, items = [], [], []

    def flush():
        if paragraph:
            blocks.append("<p>" + escape(" ".join(paragraph)) + "</p>")
            paragraph.clear()
        if items:
            blocks.append("<ul>" + "".join("<li>" + escape(x) + "</li>" for x in items) + "</ul>")
            items.clear()

    for line in body.splitlines():
        line = line.strip()
        if not line:
            flush()
        elif line.startswith("## "):
            flush()
            blocks.append("<h2>" + escape(line[3:].strip()) + "</h2>")
        elif line.startswith("- "):
            if paragraph:
                flush()
            items.append(line[2:].strip())
        else:
            if items:
                flush()
            paragraph.append(line)
    flush()
    require(bool(blocks), "an edition has an empty body")
    return "\n".join(blocks)


def read_source(source):
    site = json.loads(bounded_text(source / "site.json", 2_000_000), object_pairs_hook=unique_keys)
    object_keys(site, ("format","origin","locales","default_locale","home","names","sections","frames","provenance","nodes","edges"), "site")
    require(site["format"] == SOURCE_FORMAT, "unsupported source format")
    origin = urlsplit(string(site["origin"], "origin"))
    require(origin.scheme == "https" and origin.hostname and origin.netloc == origin.hostname and
            re.fullmatch(r"[a-z0-9]+(?:[.-][a-z0-9]+)*", origin.hostname) and
            not (origin.path or origin.query or origin.fragment) and site["origin"] == "https://" + origin.hostname,
            "origin must be a lowercase HTTPS origin without port, credentials, query, path or fragment")
    locales = site["locales"]
    require(isinstance(locales, list) and locales and all(isinstance(l,str) and l in TEXT for l in locales)
            and len(set(locales)) == len(locales), "supported interface locales are en and de, without repetitions")
    require(site["default_locale"] in locales, "default_locale is missing from locales")
    localized(site["names"], locales, "site names")
    object_keys(site["provenance"], ("id","creator","notes"), "provenance")
    string(site["provenance"]["id"], "source ID", KEY)
    string(site["provenance"]["creator"], "creator")
    localized(site["provenance"]["notes"], locales, "source notes")
    require(isinstance(site["sections"],dict) and site["sections"], "sections must be a nonempty object")
    require(isinstance(site["frames"],dict) and site["frames"], "frames must be a nonempty object")
    for frame, modules in site["frames"].items():
        string(frame, "frame name", KEY)
        require(isinstance(modules,list) and all(isinstance(m,str) and m in MODULES for m in modules)
                and len(set(modules)) == len(modules) and "content" in modules and "provenance" in modules,
                f"invalid module sequence in {frame}")
    for name, section in site["sections"].items():
        string(name, "section ID", KEY)
        object_keys(section, ("frame","labels"), "section " + name)
        require(isinstance(section["frame"],str) and section["frame"] in site["frames"], f"unresolved frame in {name}")
        localized(section["labels"], locales, "section labels")
    return site


def validate_nodes(site, source):
    nodes, editions, public, routes = {}, {}, {}, set()
    require(isinstance(site["nodes"],list) and site["nodes"], "nodes must be a nonempty array")
    for node in site["nodes"]:
        object_keys(node, ("id","type","section","visibility","status","version","updated","editions"), "node", ("corrections",))
        key = string(node["id"], "logical ID", KEY)
        require(key not in nodes, f"duplicate logical ID: {key}")
        nodes[key] = node
        require(isinstance(node["type"],str) and node["type"] in TYPES, f"unknown node type for {key}")
        require(isinstance(node["section"],str) and node["section"] in site["sections"], f"unknown section for {key}")
        require(node["visibility"] in ("private","public") and node["status"] in ("draft","published"), f"unknown publication state for {key}")
        string(node["version"], "edition version", VERSION_KEY)
        require(isinstance(node["updated"],str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", node["updated"]), f"invalid date for {key}")
        date.fromisoformat(node["updated"])
        require(isinstance(node["editions"],dict), f"invalid editions for {key}")
        if node["visibility"] != "public" or node["status"] != "published":
            continue
        corrections = node.get("corrections", [])
        require(isinstance(corrections, list), "corrections must be an array")
        last_date, versions = "", set()
        for change in corrections:
            object_keys(change, ("version","date","notes"), "correction")
            version = string(change["version"], "correction version", VERSION_KEY)
            dated = string(change["date"], "correction date")
            require(re.fullmatch(r"\d{4}-\d{2}-\d{2}",dated) and last_date <= dated <= node["updated"],
                    "correction dates must be ordered and no later than the current revision")
            date.fromisoformat(dated)
            require(version not in versions and tuple(map(int,version.split("."))) <= tuple(map(int,node["version"].split("."))),
                    "correction version duplicated or newer than current version")
            localized(change["notes"], site["locales"], "correction notes")
            last_date = dated
            versions.add(version)
        require(site["default_locale"] in node["editions"], f"missing default edition for {key}")
        public[key] = node
        for locale, ed in node["editions"].items():
            require(locale in site["locales"], f"unsupported locale for {key}: {locale}")
            object_keys(ed, ("slug","title","summary","teaser","navigation","body"), f"{key}.{locale}", ("download_lines",))
            slug = string(ed["slug"], "edition slug", KEY)
            disk_path = f"{locale}/{slug}/index.html"
            require(disk_path not in routes, f"duplicate canonical route: {disk_path}")
            routes.add(disk_path)
            for field in ("title","summary","teaser","navigation"):
                string(ed[field], key + "." + field)
            if "download_lines" in ed:
                lines = ed["download_lines"]
                require(node["type"] == "product" and isinstance(lines, list) and 1 <= len(lines) <= 60,
                        "downloads require a product and a nonempty text-line list")
                for line in lines:
                    string(line, "download line")
                    require("\n" not in line and "\r" not in line, "each download line must be a single line")
            editions[key,locale] = {
                "page":disk_path, "url":site["origin"] + f"/{locale}/{slug}/",
                "manifest":f"manifests/v1/{key}.{locale}.json", "body":markup(body_text(source, ed["body"])),
            }
    require(isinstance(site["home"],str) and site["home"] in public, "home must be a published public node")
    return nodes, public, editions


def validate_edges(site, nodes, public):
    require(isinstance(site["edges"],list), "edges must be an array")
    kept, seen = [], set()
    for edge in site["edges"]:
        object_keys(edge, ("from","relation","to","visibility"), "edge")
        a,r,b = (string(edge[k], "edge " + k) for k in ("from","relation","to"))
        require(a in nodes and b in nodes and a != b, f"unresolved or reflexive edge: {a} -> {b}")
        require(r in INVERSE and nodes[b]["type"] in ALLOWED_TARGET[r], f"invalid relation or target: {r} -> {b}")
        require(edge["visibility"] in ("public","private"), "unknown edge visibility")
        require((a,r,b) not in seen, f"duplicate assertion: {a}, {r}, {b}")
        seen.add((a,r,b))
        if edge["visibility"] == "public" and a in public and b in public:
            kept.append({"from":a,"relation":r,"to":b,"visibility":"public"})
    return sorted(kept, key=lambda e:(e["from"],e["relation"],e["to"]))


def read_slots(source):
    slots = json.loads(bounded_text(source / "slots.json", 65536), object_pairs_hook=unique_keys)
    require(isinstance(slots, list) and len(slots) == 2, "declare the related and house_offer slots")
    policies = {
        "related": ("editorial_relation_then_id", "empty_state", "editorial"),
        "house_offer": ("outgoing_commercial_offer_then_id", "omit", "house"),
    }
    results, ids = {}, set()
    for spec in slots:
        object_keys(spec, ("slot_id","component","allowed_types","context","payload_ref","locale",
                           "placement","max_items","selection_policy","fallback","disclosure"), "slot")
        key = string(spec["slot_id"], "slot ID", KEY)
        name = string(spec["component"], "slot component")
        require(key not in ids and name in policies and name not in results, "duplicate or unknown slot")
        require(spec["context"] == "edition" and spec["payload_ref"] == "relationships"
                and spec["locale"] == "edition-with-default-fallback" and spec["placement"] == "frame",
                "unsupported slot context, payload, locale or placement")
        require((spec["selection_policy"],spec["fallback"],spec["disclosure"]) == policies[name],
                "invalid selection, fallback or disclosure for " + name)
        allowed = spec["allowed_types"]
        require(isinstance(allowed,list) and allowed and all(isinstance(t,str) and t in TYPES for t in allowed)
                and len(set(allowed)) == len(allowed), "invalid eligible node types")
        require(name != "house_offer" or allowed == ["product"], "house offers require product targets")
        require(type(spec["max_items"]) is int and 1 <= spec["max_items"] <= 100, "invalid slot limit")
        results[name] = spec
        ids.add(key)
    return results


def select_slots(public, frame, relationships, slots):
    placements = []
    for component in frame:
        if component not in slots:
            continue
        slot = slots[component]
        matched = []
        for link in relationships:
            if public[link["target_id"]]["type"] not in slot["allowed_types"]:
                continue
            commercial = link["asserted_relation"] == "commercial_offer"
            if component == "related" and not commercial:
                matched.append(link)
            elif component == "house_offer" and commercial and link["direction"] == "outgoing":
                matched.append(link)
        matched.sort(key=lambda l:(l["asserted_relation"],l["target_id"],l["direction"]))
        placements.append({"slot_id":slot["slot_id"],"component":component,"disclosure":slot["disclosure"],
                           "fallback":slot["fallback"],"selected":matched[:slot["max_items"]]})
    return placements


def target_locale(editions, target, requested, default):
    return requested if (target,requested) in editions else default


def incident(key, edges, editions, locale, default):
    result = []
    for edge in edges:
        if key == edge["from"]:
            direction, target, role = "outgoing", edge["to"], edge["relation"]
        elif key == edge["to"]:
            direction, target, role = "incoming", edge["from"], INVERSE[edge["relation"]]
        else:
            continue
        lang = target_locale(editions,target,locale,default)
        result.append({"direction":direction,"relation":role,"asserted_relation":edge["relation"],
                       "target_id":target,"target_locale":lang,"target_url":editions[target,lang]["url"]})
    return result


def relative(page, target):
    return posixpath.relpath(target, posixpath.dirname(page) or ".")


def anchor(page, target, label, lang=None, download=False):
    language = f' hreflang="{escape(lang)}" lang="{escape(lang)}"' if lang else ""
    attribute = " download" if download else ""
    return f'<a href="{escape(relative(page,target))}"{language}{attribute}>{escape(label)}</a>'


def html_frame(locale, title, description, canonical, page, head, body):
    style = escape(relative(page,"assets/site.css"))
    return (f'<!doctype html>\n<html lang="{locale}"><head><meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{escape(title)}</title>\n<meta name="description" content="{escape(description)}">\n'
            f'<link rel="canonical" href="{escape(canonical)}">\n<link rel="stylesheet" href="{style}">\n'
            f'{head}</head><body>{body}</body></html>\n').encode()


def render(site, public, editions, key, locale, manifest):
    node, ed, record = public[key], public[key]["editions"][locale], editions[key,locale]
    page, lang, section = record["page"], TEXT[locale], site["sections"][node["section"]]
    home_id = site["home"]
    home_lang = target_locale(editions,home_id,locale,site["default_locale"])
    home = anchor(page, editions[home_id,home_lang]["page"], site["names"][home_lang], home_lang)
    alternates = []
    switch = []
    for other in site["locales"]:
        if (key,other) in editions:
            dest = editions[key,other]
            alternates.append(f'<link rel="alternate" hreflang="{other}" href="{escape(dest["url"])}">')
            switch.append(anchor(page,dest["page"],TEXT[other]["language_name"],other))
    alternates.append(f'<link rel="alternate" hreflang="x-default" href="{escape(editions[key,site["default_locale"]]["url"])}">')
    alternates.append(f'<link rel="alternate" type="application/json" href="{escape(relative(page,record["manifest"]))}">')
    section_nav = []
    for sibling in sorted(public):
        if sibling != key and public[sibling]["section"] == node["section"] and (sibling,locale) in editions:
            value = public[sibling]["editions"][locale]["navigation"]
            section_nav.append(anchor(page,editions[sibling,locale]["page"],value,locale))
    header = (f'<a class="skip" href="#main">{lang["skip"]}</a><header><div class="brand">{home}</div>'
              f'<nav aria-label="{lang["languages"]}">{" · ".join(switch)}</nav></header>')
    if section_nav:
        header += f'<nav class="section-nav" aria-label="{lang["nav"]}">{" · ".join(section_nav)}</nav>'
    title = (f'<p class="section">{escape(section["labels"][locale])} · {lang[node["type"]]}</p>'
             f'<h1>{escape(ed["title"])}</h1><p class="deck">{escape(ed["summary"])}</p>')

    parts = {"content":f'<article data-module="content">{title}\n{record["body"]}'}
    if "download_lines" in ed:
        parts["content"] += '<p>' + anchor(page,f"downloads/{key}.{locale}.txt",lang["download"],download=True) + '</p>'
    parts["content"] += '</article>'
    def card(relationship):
        target = relationship["target_id"]
        other = relationship["target_locale"]
        peer = public[target]["editions"][other]
        link = anchor(page,editions[target,other]["page"],peer["teaser"],other)
        if other != locale:
            link += f' <span>({lang["fallback"] if other == "en" else lang["fallback_de"]})</span>'
        return (f'<li data-relation="{relationship["relation"]}" data-direction="{relationship["direction"]}">'
                f'{link}<p>{escape(peer["summary"])}</p></li>')
    chosen = {slot["component"]:[card(link) for link in slot["selected"]] for slot in manifest["placements"]}
    editorial, offers = chosen.get("related",[]), chosen.get("house_offer",[])
    backlinks = [card(link) for link in manifest["relationships"]
                 if link["asserted_relation"] == "commercial_offer" and link["direction"] == "incoming"]
    related_content = ("<ul>" + "".join(editorial) + "</ul>") if editorial else f'<p class="empty">{lang["empty"]}</p>'
    parts["related"] = f'<section data-module="related" aria-labelledby="related"><h2 id="related">{lang["related"]}</h2>{related_content}</section>'
    parts["house_offer"] = ""
    if offers:
        parts["house_offer"] += (f'<aside class="house" data-module="house_offer" aria-labelledby="house"><h2 id="house">{lang["promotion"]}</h2>'
                               f'<p>{lang["disclosure"]}</p><ul>{"".join(offers)}</ul></aside>')
    if backlinks:
        parts["house_offer"] += (f'<section data-module="commercial_backlinks" aria-labelledby="guides"><h2 id="guides">{lang["used_in"]}</h2>'
                               f'<ul>{"".join(backlinks)}</ul></section>')
    parts["provenance"] = (f'<section class="source" data-module="provenance" aria-labelledby="source"><h2 id="source">{lang["source"]}</h2>'
        f'<p>{escape(site["provenance"]["notes"][locale])}</p><p>{lang["edition"]} {escape(node["version"])} · {lang["updated"]} '
        f'<time datetime="{node["updated"]}">{node["updated"]}</time></p><p>'
        + anchor(page,record["manifest"],lang["record"]) + ' · ' + anchor(page,'registry/v1/provenance.json',lang["source_file"]) + '</p></section>')
    if manifest["corrections"]:
        entries = "".join(f'<li><time datetime="{c["date"]}">{c["date"]}</time> · {escape(c["version"])} · {escape(c["note"])}</li>'
                          for c in manifest["corrections"])
        parts["provenance"] = parts["provenance"].removesuffix("</section>") + f'<h3>{lang["corrections"]}</h3><ul>{entries}</ul></section>'
    modules = site["frames"][section["frame"]]
    require(not editorial or "related" in modules, f"frame hides editorial relationships for {key}")
    require(not (offers or backlinks) or "house_offer" in modules, f"frame hides commercial relationships for {key}")
    body = header + '<main id="main">' + "\n".join(parts[m] for m in modules) + '</main>'
    return html_frame(locale, ed["title"] + " · " + site["names"][locale], ed["summary"], record["url"], page,
                      "\n".join(alternates) + "\n", body)


def make_publication(source):
    site = read_source(source)
    slots = read_slots(source)
    nodes, public, editions = validate_nodes(site,source)
    edges = validate_edges(site,nodes,public)
    output = {"assets/site.css": (HERE / "site.css").read_bytes()}
    for schema in ("manifest","registry"):
        output[f"registry/v1/{schema}-schema.json"] = (HERE / "schemas" / f"{schema}.schema.json").read_bytes()
    output["registry/v1/provenance.json"] = dumps(site["provenance"])
    index = {"format":"synapse-foundations/registry/v1","visibility":"public", "nodes":[], "edges":edges}
    for key, node in sorted(public.items()):
        node_urls = {locale:editions[key,locale]["url"] for locale in sorted(node["editions"])}
        index["nodes"].append({"id":key,"type":node["type"],"version":node["version"],"editions":node_urls})
        for locale, ed in sorted(node["editions"].items()):
            rec = editions[key,locale]
            links = incident(key,edges,editions,locale,site["default_locale"])
            frame = site["frames"][site["sections"][node["section"]]["frame"]]
            manifest = {
                "format":"synapse-foundations/edition/v1", "visibility":"public",
                "id":key, "type":node["type"], "section":node["section"],"locale":locale,
                "version":node["version"],"updated":node["updated"],"canonical":rec["url"],"title":ed["title"],
                "summary":ed["summary"], "source":site["provenance"]["id"], "alternates":node_urls,
                "relationships":links,"placements":select_slots(public,frame,links,slots),
                "corrections":[{"version":c["version"],"date":c["date"],"note":c["notes"][locale]} for c in node.get("corrections",[])],
            }
            output[rec["manifest"]] = dumps(manifest)
            output[rec["page"]] = render(site,public,editions,key,locale,manifest)
            if "download_lines" in ed:
                output[f"downloads/{key}.{locale}.txt"] = ("\n".join(ed["download_lines"]) + "\n").encode()
    output["registry/v1/index.json"] = dumps(index)
    home, default = site["home"], site["default_locale"]
    available = [loc for loc in site["locales"] if (home,loc) in editions]
    options = "".join("<li>" + anchor("index.html",editions[home,loc]["page"],site["names"][loc] + " · " + TEXT[loc]["language_name"],loc) + "</li>" for loc in available)
    home_title = site["names"][default]
    home_ed = public[home]["editions"][default]
    body = f'<main id="main"><h1>{escape(home_title)}</h1><p>{escape(home_ed["summary"])}</p><ul>{options}</ul></main>'
    output["index.html"] = html_frame(default,home_title,home_ed["summary"],site["origin"] + "/","index.html","",body)
    report = {"product":"SYN-S000","version":VERSION,"public_nodes":len(public),"public_edges":len(edges),
              "editions":len(editions),"homepages":1,"downloads":sum(p.startswith("downloads/") for p in output),
              "html_pages":sum(p.endswith(".html") for p in output),"manifests":len(editions),"files":len(output)}
    report["tree_sha256"] = sha256("".join(sha256(data).hexdigest()+"  "+name+"\n" for name,data in sorted(output.items())).encode()).hexdigest()
    return output, report


def publish(files, target):
    def identical():
        if target.is_symlink() or not target.is_dir():
            return False
        entries = list(target.rglob("*"))
        return not any(p.is_symlink() for p in entries) and {
            p.relative_to(target).as_posix() for p in entries if p.is_file()} == files.keys() and all(
            (target/name).read_bytes() == data for name, data in files.items())

    require(not target.is_symlink(), "output is a symbolic link")
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        require(identical(), "existing output differs; choose a fresh destination")
        return
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".synapse-s000-",dir=target.parent) as temp:
        staged = Path(temp) / "site"
        for name, data in files.items():
            dest = staged / name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
        try:
            staged.rename(target)
        except OSError as err:
            if err.errno not in (errno.EEXIST,errno.ENOTEMPTY) or not identical():
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="directory containing site.json and bodies/")
    parser.add_argument("--out", type=Path, required=True, help="new, empty, or identical output directory")
    parser.add_argument("--version",action="version",version=VERSION)
    args = parser.parse_args()
    try:
        require(not args.source.is_symlink() and not args.out.is_symlink(),"source and destination must not be symbolic links")
        source, target = args.source.resolve(), args.out.resolve()
        require(source != target and source not in target.parents and target not in source.parents,
                "source and output must use separate directory trees")
        require(target.parent != target, "invalid target")
        files, report = make_publication(source)
        publish(files,target)
        print(dumps(report).decode().rstrip())
    except (ValueError,OSError) as exc:
        print(f"SYN-S000: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
