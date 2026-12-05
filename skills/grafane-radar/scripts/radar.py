"""Assess one capability using the portable RADAR discovery edition."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

RESOURCES = Path(__file__).resolve().parents[1] / "references"
VERSION = "0.1.0"
DEFAULT_CHECK = ["Return the deterministic result"]
MAX_PACKET_BYTES = 262144


def fingerprint(binding):
    canonical = json.dumps(binding, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def environment(req, task, scope, ready):
    def finding(cls,action,*reasons):
        return cls,action,list(reasons)
    blocked = [key for key,ok in ready.items() if not ok]
    if blocked:
        return finding("missing_prerequisite","clarify",*["dependency:"+x for x in sorted(blocked)])
    constraints = [c["state"] for c in task["constraints"]]
    if "unmet" in constraints:
        return finding("incompatible","investigate","declared_constraint_unmet")
    if "unknown" in constraints:
        return finding("unresolved","clarify","constraint_requires_review")
    if not req["operation"] or not req["format"] or not req["runtime"] or not req["acceptance"]:
        return finding("unresolved","clarify","task_fields_incomplete")
    grant = req["permission"]
    if grant and scope["permissions"].get(grant) != "granted":
        return finding("unauthorized","request_access","permission:"+grant)
    missing = [s for s in req["resources"] if scope["resources"].get(s)!="available"]
    if missing:
        return finding("missing_prerequisite","clarify",*["resource:"+s for s in sorted(missing)])
    rt = scope["runtimes"].get(req["runtime"],"unknown")
    if rt=="unavailable":
        return finding("incompatible","investigate","runtime_unavailable")
    if rt=="unknown":
        return finding("missing_prerequisite","clarify","runtime_access_unknown")
    return None

def local_status(tool, req, scope):
    if (req["format"] not in tool["formats"] or req["runtime"] not in tool["runtimes"]
            or req["operation"] in tool["blocked_operations"]):
        return "incompatible","interface_or_limit",[]
    if any(scope["permissions"].get(p)!="granted" for p in tool["requires_permissions"]):
        return "unauthorized","tool_permission",[]
    rows = [r for r in tool["demonstrations"] if
            (r["operation"],r["format"],r["runtime"])==(req["operation"],req["format"],req["runtime"])
            and set(req["acceptance"]) <= set(r.get("criteria",DEFAULT_CHECK))]
    pins = sorted({r["evidence_sha256"] for r in rows})
    if any(r["result"]!="pass" for r in rows):
        return "unverified_capability","failed_or_unresolved_check",pins
    if req["reliability"]=="verified_receipt":
        verified=[]
        for r in rows:
            proof=r.get("receipt")
            if proof:
                binding={k:r[k] for k in ("operation","format","runtime","source","result")}
                binding.update(criteria=r.get("criteria",DEFAULT_CHECK),receipt=proof)
                if fingerprint(binding)!=r["evidence_sha256"] or proof["expected_sha256"]!=proof["observed_sha256"]:
                    return "unverified_capability","receipt_mismatch",pins
                verified.append(r["evidence_sha256"])
        if verified:
            return "sufficient","matching_pinned_receipt",sorted(set(verified))
        return "unverified_capability","receipt_unavailable",pins
    if rows:
        return "sufficient","caller_attested_demonstration",pins
    if req["reliability"]=="declared":
        return "sufficient","declaration_accepted",[]
    return "unverified_capability","missing_matching_demonstration",[]

def local_choice(req, candidates, scope, completeness):
    if not candidates:
        if completeness=="open":
            return "unresolved","investigate",["inventory_open"],[],[]
        return "missing_capability","no_match",["closed_inventory_no_operation"],[],[]
    results = [(k,*local_status(t,req,scope)) for k,t in sorted(candidates.items())]
    for cls,act in (("sufficient","use_existing"),("unverified_capability","verify"),
                    ("unauthorized","request_access"),("incompatible","investigate")):
        selected=[x for x in results if x[1]==cls]
        if selected:
            picks=[x[0] for x in selected] if cls in ("sufficient","unverified_capability") else []
            reasons=[x[0]+":"+x[2] for x in results]
            pins=sorted({pin for x in selected for pin in x[3]})
            return cls,act,reasons,picks,pins

def price_choice(item,budget):
    prices=[p for p in [item["price"],*item["other_prices"]] if p is not None]
    free=[p for p in prices if p["minor"]==0 and p["period"]=="once"]
    if free:
        return "available_free",free[0]
    if not prices:
        return "price_unknown",None
    if not budget:
        return "budget_undeclared",None
    comparable=[p for p in prices if p["currency"]==budget["currency"] and p["period"]==budget["period"]]
    if not comparable:
        return "price_incomparable",None
    best=min(comparable,key=lambda p:p["minor"])
    return ("within_budget",best) if best["minor"]<=budget["minor"] else ("over_budget",None)

def alternative(item,req,scope,budget):
    basis,price=price_choice(item,budget)
    if req["format"] not in item["formats"] or req["runtime"] not in item["runtimes"]:
        basis,price="interface_mismatch",None
    elif any(scope["permissions"].get(x)!="granted" for x in item["requires_permissions"]):
        basis,price="permission_unavailable",None
    elif (any(scope["resources"].get(x)!="available" for x in item.get("required_dependencies",[]))
          or (not item["standalone"] and not item.get("required_dependencies"))):
        basis,price="dependency_unavailable",None
    return {"id":item["id"],"relationship":item["relationship"],
            "prices":[p for p in [item["price"],*item["other_prices"]] if p is not None],
            "eligible_price":price,"basis":basis}

def recommend(cls,act,picks,alternatives,shared_budget):
    basis="local_assessment"
    if cls in ("missing_capability","incompatible"):
        eligible=[a for a in alternatives if a["eligible_price"] is not None]
        if eligible and cls=="missing_capability":
            cost=min(a["eligible_price"]["minor"] for a in eligible)
            if cost and shared_budget:
                act,picks,basis="investigate",[],"joint_budget_needs_review"
            else:
                picks=[a["id"] for a in eligible if a["eligible_price"]["minor"]==cost]
                act="consider_paid" if cost else "consider_free"
                basis="lowest_comparable_declared_price"
        elif alternatives:
            act,picks,basis="investigate",[],"review_candidate_constraints"
    return {"profile":"radar.recommendation/0.1","action":act,"picks":picks,"basis":basis,
            "alternatives":alternatives,"authorization":"none"}


class InputError(ValueError):
    """The packet is outside the public discovery edition's input contract."""


def parse_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InputError("duplicate JSON field")
        obj[key] = value
    return obj


def check(value, rule, definitions):
    """Check only the vocabulary in the locally bundled, fixed request schema."""
    if "$ref" in rule:
        check(value, definitions[rule["$ref"].removeprefix("#/$defs/")], definitions)
        return
    if "anyOf" in rule:
        for option in rule["anyOf"]:
            try:
                check(value, option, definitions)
            except InputError:
                continue
            return
        raise InputError("field does not match an allowed value type")
    if "const" in rule and value != rule["const"]:
        raise InputError("unsupported schema identifier")
    if "enum" in rule and value not in rule["enum"]:
        raise InputError("unknown enumerated value")
    kind = rule.get("type")
    types = {"object": dict, "array": list, "string": str, "integer": int,
             "boolean": bool, "null": type(None)}
    if kind is not None and type(value) is not types[kind]:
        raise InputError("field has a different type from the contract")
    if kind == "object":
        fields = rule["properties"]
        if set(rule["required"]).difference(value) or set(value).difference(fields):
            raise InputError("object has a missing or unexpected field")
        for key, item in value.items():
            check(item, fields[key], definitions)
    elif kind == "array":
        if not rule["minItems"] <= len(value) <= rule["maxItems"]:
            raise InputError("array length outside the contract")
        for item in value:
            check(item, rule["items"], definitions)
    elif kind == "string":
        if not rule.get("minLength", 0) <= len(value) <= rule.get("maxLength", MAX_PACKET_BYTES):
            raise InputError("string length outside the contract")
        if "pattern" in rule and re.search(rule["pattern"], value) is None:
            raise InputError("string format outside the contract")
    elif kind == "integer" and not rule["minimum"] <= value <= rule["maximum"]:
        raise InputError("integer outside the contract")


def load_resource(name):
    return json.loads((RESOURCES / name).read_bytes())


def keyed(rows):
    by_id = {}
    for row in rows:
        if row["id"] in by_id:
            raise InputError("duplicate inventory or catalogue ID")
        by_id[row["id"]] = row
    return by_id


def assess(packet):
    schema = load_resource("request.schema.json")
    check(packet, schema, schema["$defs"])
    if "catalogue" in packet:
        raise InputError("this edition uses its bundled dated catalogue")
    task = packet["task"]
    requirements = task["requirements"]
    if len(requirements) != 1 or requirements[0]["depends_on"]:
        raise InputError("supply one independent requirement per assessment")
    requirement = requirements[0]
    inventory = packet["inventory"]
    tools = keyed(inventory["tools"])
    scope = {field: {key: row["state"] for key, row in keyed(inventory[field]).items()}
             for field in ("permissions", "runtimes", "resources")}
    catalogue = load_resource("catalogue.json")
    items = keyed(catalogue["entries"])
    matching = {k: t for k, t in tools.items() if requirement["operation"] in t["operations"]}
    precondition = environment(requirement, task, scope, {})
    if precondition:
        classification, action, reasons = precondition
        chosen, pins = [], []
    else:
        classification, action, reasons, chosen, pins = local_choice(
            requirement, matching, scope, inventory["completeness"])
    alternatives = [alternative(item, requirement, scope, task["budget"])
                    for _, item in sorted(items.items()) if requirement["operation"] in item["operations"]]
    result = recommend(classification, action, chosen, alternatives, shared_budget=False)
    for candidate in alternatives:
        item = items[candidate["id"]]
        candidate.update(title=item["title"], destination=item["destination"],
                         price_observed_on=item["observed_on"], limitations=item["limitations"])
    return {"profile": "radar.discovery/1", "version": VERSION, "classification": classification,
            "action": result["action"], "selected": result["picks"], "reasons": reasons,
            "evidence_digests": pins, "basis": result["basis"], "alternatives": alternatives,
            "catalogue": catalogue["id"], "authorization": result["authorization"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["assess"])
    parser.add_argument("--version", action="version", version=VERSION)
    parser.parse_args()
    try:
        data = sys.stdin.buffer.read(MAX_PACKET_BYTES + 1)
        if len(data) > MAX_PACKET_BYTES:
            raise InputError("packet exceeds 256 KiB")
        packet = json.loads(data.decode("utf-8"), object_pairs_hook=parse_pairs)
        answer = assess(packet)
        print(json.dumps(answer, ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False))
    except (ValueError, RecursionError, OSError) as exc:
        print(f"RADAR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
