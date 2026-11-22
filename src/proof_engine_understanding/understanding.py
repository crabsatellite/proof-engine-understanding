"""Structural evidence checks for a local reader session; never an AI grader."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from paper_infrastructure.errors import PaperInfrastructureError, ValidationError
    from paper_infrastructure.io import (
        atomic_write,
        canonical_json,
        load_json,
        resolve_inside,
        sha256_bytes,
        sha256_file,
    )
    from paper_infrastructure.positioning import ai_authorship_hits
    from paper_infrastructure.verification_receipt import verify_verification_receipt
except ModuleNotFoundError as exc:
    if exc.name == "paper_infrastructure":
        raise ModuleNotFoundError(
            "proof-engine-understanding requires Paper Infrastructure; "
            "install the reviewed paper-infrastructure component first"
        ) from exc
    raise

__all__ = [
    "DIMENSIONS",
    "KINDS",
    "ROLES",
    "FOUNDATIONAL_AXIOMS",
    "FAMILIARITY_LEVELS",
    "LEARNING_ARTIFACT_ROLES",
    "REVIEW_KINDS",
    "outcome",
    "inspect_session",
    "main",
]

DIMENSIONS = {"explain", "reason", "apply", "boundary"}
KINDS = {"motivation", "object", "assumption", "statement", "proof-step", "boundary", "contribution"}
ROLES = {"manuscript-source", "manuscript-pdf", "formal-source", "theorem-map", "inventory", "review", "kernel-policy", "kernel-receipt"}
FOUNDATIONAL_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
FAMILIARITY_LEVELS = {"can-use", "recognize", "unfamiliar"}
LEARNING_ARTIFACT_ROLES = {"interactive-html", "supporting-source", "visual", "worksheet"}
REVIEW_KINDS = ("correspondence", "linear-reading", "coverage", "authorship")


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _array(value: object, label: str) -> list:
    if not isinstance(value, list):
        raise ValidationError(f"{label} must be an array")
    return value


def _unique_text_array(value: object, label: str) -> list[str]:
    values = _array(value, label)
    if not values or not all(_text(item) for item in values):
        raise ValidationError(f"{label} must be a nonempty string array")
    if len(values) != len(set(values)):
        raise ValidationError(f"{label} must contain distinct values")
    return values


def _optional_unique_text_array(value: object, label: str) -> list[str]:
    if value is None:
        return []
    values = _array(value, label)
    if not all(_text(item) for item in values):
        raise ValidationError(f"{label} must be a string array")
    if len(values) != len(set(values)):
        raise ValidationError(f"{label} must contain distinct values")
    return values


def _independent_review_policy(manifest: dict) -> dict[str, object]:
    raw = manifest.get("independent_review_policy")
    if raw is None:
        return {"enabled": True}
    if not isinstance(raw, dict):
        raise ValidationError("Outcome independent_review_policy must be an object")
    enabled = raw.get("enabled", True)
    if not isinstance(enabled, bool):
        raise ValidationError("Outcome independent_review_policy.enabled must be true or false")
    reason = raw.get("reason")
    if enabled is False and not _text(reason):
        raise ValidationError(
            "Disabling independent review requires a nonempty independent_review_policy.reason"
        )
    if reason is not None and not _text(reason):
        raise ValidationError("Outcome independent_review_policy.reason must be nonempty when present")
    policy: dict[str, object] = {"enabled": enabled}
    if _text(reason):
        policy["reason"] = reason.strip()
    return policy


def _review_identity_context(
    policy: dict[str, object],
    human_ids: list[str],
    preparation_actor_ids: list[str],
) -> dict[str, object]:
    return {
        "independent_review_policy": policy,
        "responsible_human_author_ids": human_ids,
        "preparation_actor_ids": preparation_actor_ids,
    }


def _review_assurance(manifest: dict, gaps: list[str]) -> dict[str, object]:
    policy = _independent_review_policy(manifest)
    review_ready = not any(gap.startswith("readiness:") for gap in gaps)
    if policy["enabled"] is True:
        return {
            "enabled": True,
            "status": "recorded-pass" if review_ready else "required-with-gaps",
            "assurance": (
                "independent-review-recorded"
                if review_ready
                else "independent-review-incomplete"
            ),
            "reason": None,
            "substantive_reviews_ready": review_ready,
            "identity_claim": "requires-real-world-substantiation",
        }
    return {
        "enabled": False,
        "status": "disabled-by-policy",
        "assurance": "substantive-reviews-without-independent-assurance",
        "reason": policy["reason"],
        "substantive_reviews_ready": review_ready,
        "identity_claim": "independence-not-claimed",
    }


def _validate_human_endpoint_review(
    review: Any, roots: list[str], artifacts: dict[str, dict],
) -> None:
    """Check coverage and current artifact identity of the declared human review."""
    if not isinstance(review, dict) or review.get("reviewer_kind") != "human" or not _text(review.get("reviewer_id")):
        raise ValidationError("Endpoint review requires a declared human reviewer and reviewer_id")
    reviewed_roles = {
        "manuscript-source", "manuscript-pdf", "formal-source",
        "theorem-map", "kernel-policy", "kernel-receipt",
    }
    expected = {
        artifact_id: artifact["sha256"] for artifact_id, artifact in artifacts.items()
        if artifact["role"] in reviewed_roles
    }
    if review.get("artifact_hashes") != expected:
        raise ValidationError("Human endpoint review does not match the current paper and proof")
    endpoints = _array(review.get("endpoints"), "Human endpoint judgments")
    matched: set[str] = set()
    for entry in endpoints:
        if not isinstance(entry, dict) or not all(
            _text(entry.get(field)) for field in ("lean_declaration", "human_observation")
        ):
            raise ValidationError("Each human endpoint judgment needs a declaration and observation")
        _unique_text_array(entry.get("paper_locators"), "Human-reviewed paper locations")
        declaration = entry["lean_declaration"]
        if entry.get("decision") != "match" or declaration in matched:
            raise ValidationError("Human endpoint review has a duplicate or an unresolved judgment")
        matched.add(declaration)
    if matched != set(roots):
        raise ValidationError("Human endpoint review must cover every exact kernel endpoint")


def outcome(project: Path, relative: str) -> tuple[dict, dict[str, dict], list[dict], list[str]]:
    manifest_path = resolve_inside(project, relative)
    manifest = load_json(manifest_path)
    if manifest.get("schema_version") != 1 or not _text(manifest.get("outcome_id")):
        raise ValidationError("Outcome needs schema_version=1 and outcome_id")
    artifacts: dict[str, dict] = {}
    paths: set[str] = set()
    for item in _array(manifest.get("artifacts"), "Outcome artifacts"):
        if not isinstance(item, dict) or not _text(item.get("id")) or item.get("role") not in ROLES:
            raise ValidationError("Malformed outcome artifact")
        path = resolve_inside(project, item.get("path", ""))
        key = str(path).casefold()
        if item["id"] in artifacts or key in paths:
            raise ValidationError("Duplicate outcome artifact ID or path")
        if not path.is_file() or sha256_file(path) != item.get("sha256"):
            raise ValidationError(f"Outcome artifact missing or drifted: {item['id']}")
        paths.add(key)
        artifacts[item["id"]] = item
    if not ROLES <= {item["role"] for item in artifacts.values()}:
        raise ValidationError("Outcome is missing required artifact roles")

    def selected(name: str, role: str) -> dict:
        value = artifacts.get(manifest.get(name))
        if value is None or value["role"] != role:
            raise ValidationError(f"Outcome {name} must select an artifact with role {role}")
        return value

    authorship = manifest.get("authorship")
    if not isinstance(authorship, dict):
        raise ValidationError("Outcome authorship contract is required")
    independent_review_policy = _independent_review_policy(manifest)
    human_ids = _unique_text_array(
        authorship.get("responsible_human_author_ids"),
        "Responsible human author IDs",
    )
    preparation_actor_ids = _optional_unique_text_array(
        authorship.get("preparation_actor_ids"),
        "Preparation actor IDs",
    )
    components = _array(authorship.get("agent_components"), "Authorship agent components")
    if not components or not all(
        isinstance(component, dict)
        and _text(component.get("name"))
        and _text(component.get("role_summary"))
        for component in components
    ):
        raise ValidationError(
            "Authorship agent components require nonempty name and role_summary"
        )
    human_keys = {author_id.strip().casefold() for author_id in human_ids}
    component_keys = {component["name"].strip().casefold() for component in components}
    if human_keys & component_keys:
        raise ValidationError("An AI agent component cannot occupy a human author position")
    disclosure_artifact_id = authorship.get("disclosure_artifact_id")
    disclosure_artifact = artifacts.get(disclosure_artifact_id)
    if (
        not _text(disclosure_artifact_id)
        or disclosure_artifact is None
        or disclosure_artifact["role"] != "manuscript-source"
    ):
        raise ValidationError(
            "Authorship disclosure_artifact_id must select a manuscript-source artifact"
        )
    if not _text(authorship.get("disclosure_locator")):
        raise ValidationError("Authorship disclosure_locator is required")
    disclosure_excerpt = authorship.get("disclosure_excerpt")
    responsibility = authorship.get("human_responsibility_statement")
    if not _text(disclosure_excerpt) or not _text(responsibility):
        raise ValidationError(
            "Authorship disclosure excerpt and human responsibility statement are required"
        )
    try:
        disclosure_source = resolve_inside(
            project, disclosure_artifact["path"]
        ).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValidationError(
            "Authorship disclosure manuscript source must be UTF-8 text"
        ) from exc
    if disclosure_excerpt not in disclosure_source:
        raise ValidationError(
            "Authorship disclosure excerpt is missing or drifted from the selected manuscript source"
        )
    if responsibility not in disclosure_excerpt:
        raise ValidationError(
            "Human responsibility statement must be an exact part of the disclosure excerpt"
        )
    for manuscript_artifact in artifacts.values():
        if manuscript_artifact["role"] != "manuscript-source":
            continue
        try:
            manuscript_source = resolve_inside(
                project, manuscript_artifact["path"]
            ).read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            # Binary originals remain hash-bound and covered by correspondence review.
            continue
        authorship_hits = ai_authorship_hits(manuscript_source)
        if authorship_hits:
            raise ValidationError(
                "Outcome manuscript source contains an AI authorship or generation stamp: "
                + manuscript_artifact["id"] + ": " + ", ".join(authorship_hits)
            )
    citation_keys = _unique_text_array(
        authorship.get("proof_engine_citation_keys"),
        "Proof Engine citation keys",
    )
    if not all(key in disclosure_excerpt for key in citation_keys):
        raise ValidationError(
            "Every Proof Engine citation key must be present in the disclosure excerpt"
        )
    authorship_sha256 = sha256_bytes(canonical_json(authorship))
    review_identity_context_sha256 = sha256_bytes(
        canonical_json(
            _review_identity_context(
                independent_review_policy,
                human_ids,
                preparation_actor_ids,
            )
        )
    )

    inventory_artifact = selected("inventory", "inventory")
    inventory = load_json(resolve_inside(project, inventory_artifact["path"]))
    items = _array(inventory.get("items"), "Learning inventory items")
    if inventory.get("schema_version") != 1 or not items:
        raise ValidationError("Learning inventory is empty or unsupported")
    indexed: dict[str, dict] = {}
    for item in items:
        if not isinstance(item, dict) or not _text(item.get("id")) or item["id"] in indexed:
            raise ValidationError("Learning items need unique IDs")
        if item.get("kind") not in KINDS or not _text(item.get("paper_locator")):
            raise ValidationError("Learning item needs a kind and paper locator")
        dims = _array(item.get("dimensions"), "Item dimensions")
        if len(dims) != 4 or set(dims) != DIMENSIONS:
            raise ValidationError("Every learning item needs explain/reason/apply/boundary")
        if item["kind"] in {"object", "assumption", "statement", "proof-step"} and not _text(item.get("formal_locator")):
            raise ValidationError("Mathematical learning item needs a formal locator")
        deps = _array(item.get("prerequisites"), "Item prerequisites")
        if not all(_text(x) for x in deps) or len(deps) != len(set(deps)):
            raise ValidationError("Invalid learning prerequisites")
        indexed[item["id"]] = item
    if not KINDS <= {item["kind"] for item in items}:
        raise ValidationError("Inventory must cover every required content kind")
    visited: set[str] = set()
    active: set[str] = set()

    def visit(item_id: str) -> None:
        if item_id not in indexed or item_id in active:
            raise ValidationError("Learning prerequisites are missing or cyclic")
        if item_id in visited:
            return
        active.add(item_id)
        for dep in indexed[item_id]["prerequisites"]:
            visit(dep)
        active.remove(item_id)
        visited.add(item_id)

    for item_id in indexed:
        visit(item_id)
    policy_artifact = selected("kernel_policy", "kernel-policy")
    policy = load_json(resolve_inside(project, policy_artifact["path"]))
    kernel = policy.get("kernel_contract", {})
    if policy.get("trust_mode") != "kernel-only" or kernel.get("trust_zero") is not True:
        raise ValidationError("Outcome requires a trust-zero kernel-only policy")
    axioms = kernel.get("allowed_axioms")
    if not isinstance(axioms, list) or not set(axioms) <= FOUNDATIONAL_AXIOMS:
        raise ValidationError("Kernel-only outcome allows only explicit foundational axioms")
    roots = manifest.get("kernel_endpoints")
    if not isinstance(roots, list) or not roots or not all(_text(x) for x in roots) or roots != kernel.get("endpoint_declarations"):
        raise ValidationError("Outcome must bind the exact kernel endpoints")
    receipt_path = resolve_inside(project, policy.get("receipt_path", ""))
    if not any(x["role"] == "kernel-receipt" and resolve_inside(project, x["path"]) == receipt_path for x in artifacts.values()):
        raise ValidationError("Outcome must bind the policy's signed kernel receipt")
    entry_policy = manifest.get("entry_policy", {"human_endpoint_review_required": False})
    if (
        not isinstance(entry_policy, dict)
        or set(entry_policy) != {"human_endpoint_review_required"}
        or type(entry_policy["human_endpoint_review_required"]) is not bool
    ):
        raise ValidationError("Entry policy must declare whether human endpoint review is required")
    if entry_policy["human_endpoint_review_required"] and "human_endpoint_review" not in manifest:
        raise ValidationError("Formal first-project session requires human endpoint review")
    if "human_endpoint_review" in manifest:
        _validate_human_endpoint_review(manifest["human_endpoint_review"], roots, artifacts)
    reviews = manifest.get("reviews", {})
    if not isinstance(reviews, dict):
        raise ValidationError("Outcome reviews must be an object")
    expected = {key: item["sha256"] for key, item in artifacts.items() if item["role"] != "review"}
    gaps: list[str] = []
    if independent_review_policy["enabled"] is True and not preparation_actor_ids:
        gaps.append("readiness:preparation-actor-identity")
    preparation_keys = {
        actor_id.strip().casefold()
        for actor_id in [*human_ids, *preparation_actor_ids]
    }
    review_ids: set[str] = set()
    for kind in REVIEW_KINDS:
        artifact = artifacts.get(reviews.get(kind))
        if artifact is None or artifact["role"] != "review" or artifact["id"] in review_ids:
            raise ValidationError(
                "Readiness requires distinct correspondence, linear, coverage and authorship review artifacts"
            )
        review_ids.add(artifact["id"])
        review = load_json(resolve_inside(project, artifact["path"]))
        review_ready = (
            review.get("decision") == "pass"
            and all(_text(review.get(x)) for x in ("reviewer", "scope", "observation"))
            and review.get("artifact_hashes") == expected
        )
        if review.get("review_identity_context_sha256") != review_identity_context_sha256:
            review_ready = False
            gaps.append(f"readiness:review-identity-context:{kind}")
        reviewer = review.get("reviewer")
        if (
            independent_review_policy["enabled"] is True
            and _text(reviewer)
            and reviewer.strip().casefold() in preparation_keys
        ):
            review_ready = False
            gaps.append(f"readiness:independent-review:{kind}")
        if kind == "authorship":
            review_ready = (
                review_ready
                and review.get("authorship_contract_sha256") == authorship_sha256
            )
        if not review_ready:
            gaps.append(f"readiness:{kind}")
        if kind == "coverage" and set(review.get("item_ids", [])) != set(indexed):
            gaps.append("readiness:complete-inventory-review")
    return manifest, artifacts, items, gaps


def _verify_outcome_kernel(
    project: Path, manifest: dict, artifacts: dict[str, dict], key: Path | None,
) -> dict[str, Any]:
    if not any(
        artifact["role"] == "formal-source" and Path(artifact["path"]).suffix == ".lean"
        for artifact in artifacts.values()
    ):
        raise ValidationError("Outcome requires the corresponding Lean source")
    policy_artifact = artifacts[manifest["kernel_policy"]]
    report = verify_verification_receipt(project, policy_artifact["path"], key_path=key)
    policy = load_json(resolve_inside(project, policy_artifact["path"]))
    receipt = load_json(resolve_inside(project, policy["receipt_path"]))
    checked = {entry["path"]: entry["sha256"] for entry in receipt["scope"]["inputs"]}
    for artifact in artifacts.values():
        if artifact["role"] == "formal-source" and checked.get(artifact["path"]) != artifact["sha256"]:
            raise ValidationError("Kernel receipt does not cover every bound formal source")
    return report


def inspect_session(project: Path, relative: str, *, verify_kernel: bool = False, key: Path | None = None) -> dict[str, Any]:
    project = project.resolve()
    path = resolve_inside(project, relative)
    state = load_json(path)
    if state.get("schema_version") != 1 or not _text(state.get("reader_id")):
        raise ValidationError("Session needs schema_version=1 and an opaque reader_id")
    manifest_path = resolve_inside(project, state.get("outcome_manifest", ""))
    outcome_sha256 = sha256_file(manifest_path)
    if outcome_sha256 != state.get("outcome_manifest_sha256"):
        raise ValidationError("Outcome changed; reconcile explicitly instead of reusing old mastery")
    manifest, artifacts, items, gaps = outcome(project, state["outcome_manifest"])
    independent_review = _review_assurance(manifest, gaps)
    human_review = manifest.get("human_endpoint_review")
    human_review_assurance = None
    if human_review is not None:
        human_review_assurance = {
            "status": "declared-human-review-recorded",
            "required": manifest.get("entry_policy", {}).get("human_endpoint_review_required", False),
            "sha256": sha256_bytes(canonical_json(human_review)),
        }
    ids = {item["id"] for item in items}
    indexed = {item["id"]: item for item in items}
    item_sha256s = {item_id: sha256_bytes(canonical_json(item)) for item_id, item in indexed.items()}
    inventory_sha256 = artifacts[manifest["inventory"]]["sha256"]

    background = state.get("background", {})
    probes = background.get("probes", []) if isinstance(background, dict) else []
    background_ready = (
        isinstance(background, dict)
        and all(_text(background.get(field)) for field in ("language", "goal", "observation"))
        and isinstance(probes, list)
        and bool(probes)
        and all(
            isinstance(probe, dict)
            and _text(probe.get("prompt"))
            and _text(probe.get("response"))
            and probe.get("level") in FAMILIARITY_LEVELS
            for probe in probes
        )
    )
    if not background_ready:
        gaps.append("reader-background")

    learning_artifacts: dict[str, dict] = {}
    learning_paths: set[str] = set()
    for artifact in _array(state.get("learning_artifacts", []), "Learning artifacts"):
        if (
            not isinstance(artifact, dict)
            or not _text(artifact.get("id"))
            or artifact.get("role") not in LEARNING_ARTIFACT_ROLES
        ):
            raise ValidationError("Malformed learning artifact")
        artifact_path = resolve_inside(project, artifact.get("path", ""))
        path_key = str(artifact_path).casefold()
        if artifact["id"] in learning_artifacts or path_key in learning_paths:
            raise ValidationError("Duplicate learning artifact ID or path")
        if not artifact_path.is_file() or sha256_file(artifact_path) != artifact.get("sha256"):
            raise ValidationError(f"Learning artifact missing or drifted: {artifact['id']}")
        learning_artifacts[artifact["id"]] = artifact
        learning_paths.add(path_key)
    html_hashes = {
        artifact_id: artifact["sha256"]
        for artifact_id, artifact in learning_artifacts.items()
        if artifact["role"] == "interactive-html"
    }
    if not html_hashes:
        gaps.append("interactive-html")
    interaction_review = state.get("interaction_review", {})
    if not (
        isinstance(interaction_review, dict)
        and interaction_review.get("decision") == "pass"
        and interaction_review.get("artifact_hashes") == html_hashes
        and all(_text(interaction_review.get(field)) for field in ("reviewer", "observation"))
        and interaction_review.get("headless") is True
        and interaction_review.get("muted") is True
        and interaction_review.get("input_isolated") is True
        and interaction_review.get("clipboard_unchanged") is True
    ):
        gaps.append("interactive-html-review")

    teaching: dict[str, dict] = {}
    latest: dict[tuple[str, str], dict] = {}
    events = _array(state.get("events"), "Session events")
    event_ids: set[str] = set()
    teaching_positions: dict[str, int] = {}
    last_revisions: dict[tuple[str, str], int] = {}
    referenced_html: set[str] = set()
    for position, event in enumerate(events):
        if not isinstance(event, dict) or not _text(event.get("id")) or event["id"] in event_ids:
            raise ValidationError("Session events require unique IDs")
        event_ids.add(event["id"])
        if event.get("type") == "teach":
            taught = _array(event.get("item_ids"), "Taught items")
            if not taught or not set(taught) <= ids or not _text(event.get("observation")):
                raise ValidationError("Teaching event needs actual covered items and observation")
            if (
                event.get("outcome_manifest_sha256") != outcome_sha256
                or event.get("inventory_sha256") != inventory_sha256
                or event.get("item_sha256s") != {item_id: item_sha256s[item_id] for item_id in taught}
            ):
                raise ValidationError("Teaching event is not bound to the current outcome and items")
            referenced = _array(event.get("artifact_ids"), "Teaching artifact IDs")
            if len(referenced) != len(set(referenced)) or not set(referenced) <= set(learning_artifacts):
                raise ValidationError("Teaching event refers to an unknown or duplicate learning artifact")
            referenced_html.update(set(referenced).intersection(html_hashes))
            teaching[event["id"]] = event
            teaching_positions[event["id"]] = position
        elif event.get("type") == "audit":
            pair = (event.get("item_id"), event.get("dimension"))
            if pair[0] not in ids or pair[1] not in DIMENSIONS:
                raise ValidationError("Audit refers to an unknown item or dimension")
            if (
                event.get("outcome_manifest_sha256") != outcome_sha256
                or event.get("item_sha256") != item_sha256s[pair[0]]
            ):
                raise ValidationError("Audit event is not bound to the current outcome item")
            taught = teaching.get(event.get("teaching_id"))
            if taught is None or pair[0] not in taught["item_ids"]:
                raise ValidationError("Audit cannot precede instruction for its item")
            if event.get("assessment") not in {"pass", "revise"}:
                raise ValidationError("Audit assessment must be pass or revise")
            if event["assessment"] == "pass" and teaching_positions[event["teaching_id"]] <= last_revisions.get(pair, -1):
                raise ValidationError("A revised item dimension requires new targeted teaching before a fresh pass")
            if event["assessment"] == "revise":
                last_revisions[pair] = position
            for field in ("question", "answer", "assessor", "rationale"):
                if not _text(event.get(field)):
                    raise ValidationError(f"Audit needs an actual {field}")
            _array(event.get("gaps"), "Audit gaps")
            latest[pair] = event
        else:
            raise ValidationError("Unknown session event type")
    if not referenced_html:
        gaps.append("interactive-html-not-used-in-teaching")
    for item in items:
        for dimension in sorted(DIMENSIONS):
            event = latest.get((item["id"], dimension), {})
            if not (event.get("assessment") == "pass" and event.get("independent") is True
                    and event.get("fresh_task") is True and event.get("solution_shown") is False
                    and event.get("gaps") == []):
                gaps.append(f"mastery:{item['id']}:{dimension}")
    questions = _array(state.get("open_questions"), "Open questions")
    if not all(_text(question) for question in questions):
        raise ValidationError("Open questions must be nonempty strings")
    if questions:
        gaps.append("unresolved-questions")
    final = state.get("final_audit", {})
    if not isinstance(final, dict):
        raise ValidationError("Final audit must be an object")
    final_ids = final.get("item_ids", [])
    if not (isinstance(final_ids, list) and len(final_ids) == len(ids) and set(final_ids) == ids
            and final.get("event_count") == len(events)
            and final.get("last_event_id") == (events[-1]["id"] if events else None)
            and final.get("outcome_manifest_sha256") == outcome_sha256
            and final.get("inventory_sha256") == inventory_sha256
            and final.get("assessment") == "pass" and final.get("independent") is True
            and final.get("fresh_task") is True and final.get("solution_shown") is False
            and final.get("gaps") == [] and all(_text(final.get(x)) for x in ("question", "answer", "assessor", "rationale"))):
        gaps.append("final-cross-item-audit")
    kernel_report = _verify_outcome_kernel(project, manifest, artifacts, key) if verify_kernel else None
    completion_path = path.with_suffix(".completion.json")
    completion_state = "missing"
    if completion_path.is_file():
        try:
            prior = load_json(completion_path)
            matches = (prior.get("complete") is True and prior.get("session_sha256") == sha256_file(path)
                       and prior.get("outcome_manifest_sha256") == outcome_sha256
                       and prior.get("kernel_verified") is True
                       and prior.get("independent_review") == independent_review
                       and prior.get("human_endpoint_review") == human_review_assurance)
            completion_state = ("current" if verify_kernel and not gaps else "matching-session-unverified") if matches else "stale"
        except (PaperInfrastructureError, ValueError, TypeError):
            completion_state = "invalid"
    return {"schema_version": 1, "outcome_id": manifest["outcome_id"], "reader_id": state["reader_id"],
            "covered_dimensions": len(items) * 4 - sum(x.startswith("mastery:") for x in gaps),
            "required_dimensions": len(items) * 4, "gaps": gaps,
            "evidence_complete": not gaps, "kernel_verified": kernel_report is not None,
            "complete": not gaps and kernel_report is not None,
            "independent_review": independent_review,
            "human_endpoint_review": human_review_assurance,
            "semantic_judgment": "requires-actual-agent-review", "kernel_receipt": kernel_report,
            "completion_receipt": completion_state}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "check", "complete", "verify-completion"))
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--session", required=True)
    parser.add_argument("--outcome")
    parser.add_argument("--reader")
    parser.add_argument("--key", type=Path)
    parser.add_argument("--require-human-endpoint-review", action="store_true",
                        help="require a current human endpoint review when opening a first-project session")
    args = parser.parse_args(argv)
    if args.require_human_endpoint_review and args.command != "init":
        parser.error("--require-human-endpoint-review is an init option")
    try:
        project = args.project.resolve()
        session_path = resolve_inside(project, args.session)
        if args.command == "init":
            if session_path.exists():
                raise ValidationError("Refusing to overwrite an existing session")
            if not args.outcome or not _text(args.reader):
                raise ValidationError("init requires --outcome and --reader")
            manifest_path = resolve_inside(project, args.outcome)
            manifest_hash = sha256_file(manifest_path)
            manifest, artifacts, _, gaps = outcome(project, args.outcome)
            if args.require_human_endpoint_review and not manifest.get("entry_policy", {}).get(
                "human_endpoint_review_required", False
            ):
                raise ValidationError("Formal first-project session requires a persistent human endpoint review policy")
            if gaps:
                raise ValidationError("Outcome is not ready for a formal session: " + ", ".join(gaps))
            _verify_outcome_kernel(project, manifest, artifacts, args.key)
            if sha256_file(manifest_path) != manifest_hash:
                raise ValidationError("Outcome changed during session initialization")
            state = {"schema_version": 1, "reader_id": args.reader, "outcome_manifest": args.outcome,
                     "outcome_manifest_sha256": manifest_hash,
                     "background": {}, "learning_artifacts": [], "interaction_review": {},
                     "events": [], "open_questions": [], "final_audit": {}}
            atomic_write(session_path, canonical_json(state))
            print(json.dumps({"created": True, "complete": False}))
            return 0
        report = inspect_session(project, args.session, verify_kernel=args.command in {"complete", "verify-completion"}, key=args.key)
        if args.command == "complete" and report["complete"]:
            receipt = dict(
                report,
                session_sha256=sha256_file(session_path),
                outcome_manifest_sha256=load_json(session_path)["outcome_manifest_sha256"],
                completion_receipt="current",
            )
            atomic_write(session_path.with_suffix(".completion.json"), canonical_json(receipt))
            report["completion_receipt"] = "current"
        print(json.dumps(report, ensure_ascii=False))
        if args.command == "verify-completion":
            return 0 if report["complete"] and report["completion_receipt"] == "current" else 1
        return 0 if (report["complete"] if args.command == "complete" else report["evidence_complete"]) else 1
    except (PaperInfrastructureError, OSError, TypeError, ValueError, KeyError) as exc:
        print(json.dumps({"complete": False, "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
