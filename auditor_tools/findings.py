"""External finding records and conservative longitudinal identity matching."""

from auditor_tools.contracts import identifier, mapping, sequence
from auditor_tools.evidence import choice, digest, ids, object_schema


def finding_identity(scenario: str, rule_id: str, target_id: str) -> str:
    return "f-" + digest([scenario, rule_id, target_id])[:32]


def finding_records(payload: object) -> dict:
    doc = object_schema(payload, "auditor-findings-input/1",
                        {"run_id", "revision", "evidence_refs", "findings"})
    run = identifier(doc.get("run_id"), "run_id")
    revision = identifier(doc.get("revision"), "revision")
    registry = set(ids(doc.get("evidence_refs"), "evidence_refs"))
    results, seen = [], set()
    for raw in sequence(doc.get("findings"), "findings"):
        row = mapping(raw, "finding")
        if set(row) != {"scenario", "rule_id", "target_id", "confidence", "evidence_level", "safeguards",
                        "evidence_refs", "verification"}:
            raise ValueError("finding fields must follow auditor-findings-input/1")
        scenario, rule, target = (identifier(row[field], field)
                                  for field in ("scenario", "rule_id", "target_id"))
        key = finding_identity(scenario, rule, target)
        if key in seen:
            raise ValueError("duplicate stable finding identity")
        seen.add(key)
        confidence = choice(row["confidence"], {"high", "medium", "low"}, "confidence")
        evidence_level = choice(row["evidence_level"], {"measured", "static", "hypothesis"}, "evidence_level")
        refs = ids(row["evidence_refs"], "finding evidence_refs")
        if not refs or not set(refs) <= registry:
            raise ValueError("finding needs registered evidence references")
        safeguards = ids(row["safeguards"], "safeguards")
        verification = mapping(row["verification"], "verification")
        if set(verification) != {"status", "evidence_refs"}:
            raise ValueError("verification needs status and evidence_refs")
        status = choice(verification["status"],
                        {"unverified", "persists", "resolved", "inconclusive"}, "verification status")
        verification_refs = ids(verification["evidence_refs"], "verification evidence_refs")
        if not set(verification_refs) <= registry or (status in {"resolved", "persists"} and not verification_refs):
            raise ValueError("verification needs registered supporting evidence")
        if status == "resolved" and evidence_level == "hypothesis":
            raise ValueError("a hypothesis cannot be verified resolved")
        results.append({
            "id": key, "scenario": scenario, "rule_id": rule, "target_id": target,
            "confidence": confidence, "evidence_level": evidence_level,
            "safeguards": safeguards, "evidence_refs": refs,
            "verification": {"status": status, "evidence_refs": verification_refs},
        })
    return {"schema": "auditor-findings/1", "run_id": run, "revision": revision,
            "evidence_refs": sorted(registry), "findings": results,
            "provenance": "external-runner-asserted; references validated, claims not independently verified"}


def _validated_records(payload):
    doc = object_schema(payload, "auditor-findings/1",
                        {"run_id", "revision", "evidence_refs", "findings", "provenance"})
    rows = []
    for raw in sequence(doc.get("findings"), "findings"):
        row = mapping(raw, "finding")
        if row.get("id") != finding_identity(row.get("scenario"), row.get("rule_id"), row.get("target_id")):
            raise ValueError("finding identity does not match stable fields")
        rows.append({key: value for key, value in row.items() if key != "id"})
    return finding_records({"schema": "auditor-findings-input/1", "run_id": doc.get("run_id"),
                            "revision": doc.get("revision"), "evidence_refs": doc.get("evidence_refs"),
                            "findings": rows})


def match_findings(baseline: object, candidate: object) -> dict:
    left, right = _validated_records(baseline), _validated_records(candidate)
    before = {row["id"]: row for row in left["findings"]}
    after = {row["id"]: row for row in right["findings"]}
    return {
        "schema": "auditor-finding-history/1",
        "baseline_run": left["run_id"], "candidate_run": right["run_id"],
        "matches": [{
            "id": key,
            "status": ("not_observed" if key not in after else (
                "new" if key not in before else "matched"
            )),
            "verification": after[key]["verification"] if key in after else {
                "status": "inconclusive", "evidence_refs": [],
            },
        } for key in sorted(before.keys() | after.keys())],
        "limitations": ["Omission never establishes resolution. Renames require externally maintained stable target IDs.",
                        "Registered references are not proof that a claim or verification is correct."],
    }
