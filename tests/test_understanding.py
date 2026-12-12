"""Synthetic evidence only; these fixtures are not real kernel proofs or readers."""
from __future__ import annotations

import copy
import hmac
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from proof_engine_understanding.evidence import (
    ValidationError, canonical_json, sha256_bytes, sha256_file, verify_verification_receipt,
)
from proof_engine_understanding.understanding import (
    DIMENSIONS,
    KINDS,
    inspect_session,
    main,
    outcome,
)


def _receipt_project(root: Path) -> tuple[Path, Path]:
    (root / "proof.lean").write_text("-- Synthetic Lean source, not kernel-checked in this fixture\n", encoding="utf-8")
    (root / "checker.py").write_text(
        "from pathlib import Path\n"
        "count = Path('run-count.txt')\n"
        "value = int(count.read_text()) + 1 if count.exists() else 1\n"
        "count.write_text(str(value))\n"
        "print('kernel_audit=passed trust=0 axioms=propext')\n",
        encoding="utf-8",
    )
    policy = {
        "schema_version": 1,
        "receipt_id": "test-kernel-audit",
        "trust_mode": "kernel-only",
        "attestation_class": "current-only",
        "receipt_path": "test-kernel-audit.json",
        "input_globs": ["proof.lean", "checker.py"],
        "exclude_globs": [],
        "bind_git_head": True,
        "kernel_contract": {
            "trust_zero": True,
            "endpoint_declarations": ["Example.literalTheorem"],
            "allowed_axioms": ["propext"],
        },
        "command": {
            "argv": [sys.executable, "checker.py"],
            "cwd": ".",
            "required_output_tokens": [
                "kernel_audit=passed trust=0 axioms=propext"
            ],
            "forbidden_output_tokens": ["sorry", "admit"],
        },
    }
    policy_path = root / "verification-policy.json"
    policy_path.write_text(json.dumps(policy, indent=2) + "\n", encoding="utf-8")
    key_path = root / "signer.key"
    key_path.write_bytes(b"k" * 32)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.invalid"],
        cwd=root,
        check=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Receipt Test"],
        cwd=root,
        check=True,
    )
    subprocess.run(
        ["git", "add", "proof.lean", "checker.py", "verification-policy.json"],
        cwd=root,
        check=True,
    )
    subprocess.run(["git", "commit", "-qm", "fixture"], cwd=root, check=True)
    # A toy command and a known test key exercise the reader without any proof jobs.
    output = subprocess.check_output([sys.executable, "checker.py"], cwd=root, text=True)
    files = [
        {"path": f, "size": (root / f).stat().st_size, "sha256": sha256_file(root / f)}
        for f in ("checker.py", "proof.lean")
    ]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    receipt = {k: policy[k] for k in (
        "schema_version", "receipt_id", "trust_mode", "attestation_class", "kernel_contract"
    )}
    receipt.update({
        "scope": {
            "policy_path": policy_path.name, "policy_sha256": sha256_bytes(canonical_json(policy)),
            "input_manifest_sha256": sha256_bytes(canonical_json(files)), "git_head": head,
            "input_file_count": len(files), "inputs": files,
        },
        "command": {"argv": [sys.executable, "checker.py"], "cwd": "."},
        "execution": {
            "exit_code": 0, "started_at": "2000-01-01T00:00:00Z", "completed_at": "2000-01-01T00:00:01Z",
            "duration_ms": 1000, "output_sha256": sha256_bytes(output.encode()),
            "required_output_tokens_observed": [output.strip()],
            "forbidden_output_tokens_absent": ["sorry", "admit"],
        },
        "agent": {"agent_id": "synthetic-test", "agent_runtime": "test", "thread_id": "fixture"},
        "signer": {"scheme": "hmac-sha256", "key_id": sha256_file(key_path)[:16]},
        "archive_evidence": [],
    })
    receipt["signature"] = hmac.digest(key_path.read_bytes(), canonical_json(receipt), "sha256").hex()
    (root / policy["receipt_path"]).write_bytes(canonical_json(receipt))
    return policy_path, key_path


class UnderstandingTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="understanding-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.policy, self.key = _receipt_project(self.root)
        self.artifacts = []

        def add(item_id, role, relative, data=None):
            path = self.root / relative
            if data is not None:
                if isinstance(data, dict):
                    payload = canonical_json(data)
                elif isinstance(data, bytes):
                    payload = data
                else:
                    payload = str(data).encode()
                path.write_bytes(payload)
            self.artifacts.append({"id": item_id, "role": role, "path": relative, "sha256": sha256_file(path)})

        self.responsibility = (
            "The responsible synthetic human author assumes full responsibility "
            "for definitions, statements, proofs, citations, code, and exposition."
        )
        self.disclosure = (
            "During preparation, the synthetic human author used Proof Engine 3.0 "
            "(proof-engine-understanding) with OpenAI Codex as the selected replaceable "
            "AI-agent component. "
            + self.responsibility
        )
        add(
            "paper-original",
            "manuscript-source",
            "paper.original.bin",
            b"\x00synthetic-binary-original\xff",
        )
        add(
            "paper-disclosure",
            "manuscript-source",
            "paper-disclosure.md",
            "Synthetic complete fixture paper\n\n" + self.disclosure,
        )
        add("pdf", "manuscript-pdf", "paper.pdf", "Synthetic rendered artifact")
        add("formal", "formal-source", "proof.lean")
        add("map", "theorem-map", "theorem-map.json", {"fixture": "Example.literalTheorem"})
        self.items = [{"id": f"item-{kind}", "kind": kind, "paper_locator": f"paper.tex#{kind}",
                       "formal_locator": "Example.literalTheorem", "prerequisites": [],
                       "dimensions": sorted(DIMENSIONS)} for kind in sorted(KINDS)]
        add("inventory", "inventory", "inventory.json", {"schema_version": 1, "items": self.items})
        add("policy", "kernel-policy", self.policy.name)
        receipt_relative = json.loads(self.policy.read_text())["receipt_path"]
        add("kernel", "kernel-receipt", receipt_relative)
        self.authorship = {
            "responsible_human_author_ids": ["opaque-human-fixture-07"],
            "preparation_actor_ids": ["opaque-preparation-agent-03"],
            "agent_components": [
                {
                    "name": "OpenAI Codex",
                    "role_summary": (
                        "Selected replaceable agent component for synthetic outcome "
                        "preparation and review-fixture construction."
                    ),
                }
            ],
            "disclosure_artifact_id": "paper-disclosure",
            "disclosure_locator": "paper-disclosure.md#synthetic-disclosure",
            "disclosure_excerpt": self.disclosure,
            "human_responsibility_statement": self.responsibility,
            "proof_engine_citation_keys": ["proof-engine-understanding"],
        }
        self.independent_review_policy = {"enabled": True}
        review_identity_context_sha256 = sha256_bytes(
            canonical_json(
                {
                    "independent_review_policy": self.independent_review_policy,
                    "responsible_human_author_ids": self.authorship[
                        "responsible_human_author_ids"
                    ],
                    "preparation_actor_ids": self.authorship[
                        "preparation_actor_ids"
                    ],
                }
            )
        )
        expected = {x["id"]: x["sha256"] for x in self.artifacts}
        for kind in ("correspondence", "linear-reading", "coverage", "authorship"):
            review = {
                "decision": "pass",
                "reviewer": "opaque-independent-reviewer-11",
                "scope": "All synthetic fixture artifacts",
                "observation": "Synthetic fixture semantic review only.",
                "artifact_hashes": expected,
                "item_ids": [x["id"] for x in self.items],
                "review_identity_context_sha256": review_identity_context_sha256,
            }
            if kind == "authorship":
                review["authorship_contract_sha256"] = sha256_bytes(
                    canonical_json(self.authorship)
                )
            add(kind, "review", f"{kind}.json", review)
        self.manifest = {"schema_version": 1, "outcome_id": "synthetic-outcome", "artifacts": self.artifacts,
                         "inventory": "inventory", "kernel_policy": "policy", "kernel_endpoints": ["Example.literalTheorem"],
                         "independent_review_policy": self.independent_review_policy,
                         "authorship": self.authorship,
                         "reviews": {kind: kind for kind in ("correspondence", "linear-reading", "coverage", "authorship")}}
        (self.root / "outcome.json").write_bytes(canonical_json(self.manifest))
        self.state = {"schema_version": 1, "reader_id": "reader-fixture", "outcome_manifest": "outcome.json",
                      "outcome_manifest_sha256": sha256_file(self.root / "outcome.json"), "events": [],
                      "background": {}, "learning_artifacts": [], "interaction_review": {},
                      "open_questions": [], "final_audit": {}}

    def save(self):
        (self.root / "session.json").write_bytes(canonical_json(self.state))

    def write_manifest(self, value):
        (self.root / "outcome.json").write_bytes(canonical_json(value))

    def rebind_reviews(self, *, reviewer=None):
        policy = self.manifest.get("independent_review_policy", {"enabled": True})
        context_sha256 = sha256_bytes(
            canonical_json(
                {
                    "independent_review_policy": policy,
                    "responsible_human_author_ids": self.manifest["authorship"][
                        "responsible_human_author_ids"
                    ],
                    "preparation_actor_ids": self.manifest["authorship"].get(
                        "preparation_actor_ids", []
                    ),
                }
            )
        )
        expected = {
            artifact["id"]: artifact["sha256"]
            for artifact in self.manifest["artifacts"]
            if artifact["role"] != "review"
        }
        for artifact in self.manifest["artifacts"]:
            if artifact["role"] != "review":
                continue
            review_path = self.root / artifact["path"]
            review = json.loads(review_path.read_text(encoding="utf-8"))
            review["artifact_hashes"] = expected
            review["review_identity_context_sha256"] = context_sha256
            if reviewer is not None:
                review["reviewer"] = reviewer
            if artifact["id"] == "authorship":
                review["authorship_contract_sha256"] = sha256_bytes(
                    canonical_json(self.manifest["authorship"])
                )
            review_path.write_bytes(canonical_json(review))
            artifact["sha256"] = sha256_file(review_path)
        self.write_manifest(self.manifest)
        self.state["outcome_manifest_sha256"] = sha256_file(
            self.root / "outcome.json"
        )

    def fill(self):
        ids = [x["id"] for x in self.items]
        outcome_sha256 = self.state["outcome_manifest_sha256"]
        inventory_sha256 = next(x["sha256"] for x in self.artifacts if x["id"] == "inventory")
        item_sha256s = {item["id"]: sha256_bytes(canonical_json(item)) for item in self.items}
        html = self.root / "lesson.html"
        html.write_text("<!doctype html><title>Synthetic interaction</title>", encoding="utf-8")
        html_sha256 = sha256_file(html)
        self.state["background"] = {
            "language": "English",
            "goal": "Understand the synthetic fixture",
            "observation": "The reader recognized the statement but not its proof dependency.",
            "probes": [{"prompt": "Example.literalTheorem", "response": "I recognize the name.",
                        "level": "recognize"}],
        }
        self.state["learning_artifacts"] = [
            {"id": "lesson", "role": "interactive-html", "path": "lesson.html",
             "sha256": html_sha256}
        ]
        self.state["interaction_review"] = {
            "decision": "pass", "reviewer": "Synthetic browser reviewer",
            "observation": "Synthetic headless interaction review only.",
            "artifact_hashes": {"lesson": html_sha256},
            "headless": True, "muted": True, "input_isolated": True,
            "clipboard_unchanged": True,
        }
        self.state["events"] = [{"id": "teach-1", "type": "teach", "item_ids": ids,
                                 "observation": "Synthetic instruction event.",
                                 "outcome_manifest_sha256": outcome_sha256,
                                 "inventory_sha256": inventory_sha256,
                                 "item_sha256s": item_sha256s,
                                 "artifact_ids": ["lesson"]}]
        for item in ids:
            for dimension in sorted(DIMENSIONS):
                self.state["events"].append({"id": f"{item}-{dimension}", "type": "audit",
                    "item_id": item, "dimension": dimension, "teaching_id": "teach-1",
                    "outcome_manifest_sha256": outcome_sha256,
                    "item_sha256": item_sha256s[item],
                    "question": "Synthetic unseen question", "answer": "Synthetic raw reader response",
                    "assessor": "Synthetic assessor", "rationale": "Fixture semantic assessment only.",
                    "assessment": "pass", "gaps": [], "independent": True,
                    "fresh_task": True, "solution_shown": False})
        self.state["final_audit"] = {"item_ids": ids, "event_count": len(self.state["events"]),
             "last_event_id": self.state["events"][-1]["id"],
             "outcome_manifest_sha256": outcome_sha256, "inventory_sha256": inventory_sha256,
             "question": "Synthetic cross-item question", "answer": "Synthetic raw response",
             "assessor": "Synthetic assessor", "rationale": "Synthetic whole-chain judgment.",
             "assessment": "pass", "independent": True, "fresh_task": True,
             "solution_shown": False, "gaps": []}

    def test_status_label_and_html_do_not_earn_mastery(self):
        self.state["status"] = "complete"
        self.save()
        result = inspect_session(self.root, "session.json")
        self.assertFalse(result["complete"])
        self.assertEqual(result["covered_dimensions"], 0)
        self.assertEqual(result["required_dimensions"], len(self.items) * 4)

    def test_authorship_accepts_opaque_human_id_and_free_text_agent_role(self):
        manifest, _, _, gaps = outcome(self.root, "outcome.json")
        self.assertEqual(
            manifest["authorship"]["responsible_human_author_ids"],
            ["opaque-human-fixture-07"],
        )
        self.assertIn(
            "synthetic outcome preparation",
            manifest["authorship"]["agent_components"][0]["role_summary"],
        )
        self.assertEqual(
            manifest["authorship"]["disclosure_artifact_id"],
            "paper-disclosure",
        )
        self.assertEqual(
            (self.root / "paper.original.bin").read_bytes(),
            b"\x00synthetic-binary-original\xff",
        )
        self.assertEqual(gaps, [])

    def test_independent_review_defaults_enabled(self):
        del self.manifest["independent_review_policy"]
        self.write_manifest(self.manifest)
        _, _, _, gaps = outcome(self.root, "outcome.json")
        self.assertEqual(gaps, [])

    def test_enabled_review_needs_preparation_identity_and_independent_reviewer(self):
        del self.manifest["authorship"]["preparation_actor_ids"]
        self.rebind_reviews(
            reviewer=self.manifest["authorship"]["responsible_human_author_ids"][0]
        )
        gaps = outcome(self.root, "outcome.json")[3]
        self.assertIn("readiness:preparation-actor-identity", gaps)
        for kind in ("correspondence", "linear-reading", "coverage", "authorship"):
            self.assertIn(f"readiness:independent-review:{kind}", gaps)

    def test_review_identity_context_is_required_for_old_manifests(self):
        review_path = self.root / "correspondence.json"
        review = json.loads(review_path.read_text(encoding="utf-8"))
        del review["review_identity_context_sha256"]
        review_path.write_bytes(canonical_json(review))
        for artifact in self.manifest["artifacts"]:
            if artifact["id"] == "correspondence":
                artifact["sha256"] = sha256_file(review_path)
                break
        self.write_manifest(self.manifest)
        gaps = outcome(self.root, "outcome.json")[3]
        self.assertIn("readiness:review-identity-context:correspondence", gaps)

    def test_disabling_independent_review_requires_reason(self):
        self.manifest["independent_review_policy"] = {"enabled": False}
        self.write_manifest(self.manifest)
        with self.assertRaisesRegex(ValidationError, "requires a nonempty"):
            outcome(self.root, "outcome.json")

    def test_disabled_policy_allows_self_review_with_explicit_downgrade(self):
        self.manifest["independent_review_policy"] = {
            "enabled": False,
            "reason": "The synthetic single-actor exercise has no second reviewer.",
        }
        self.rebind_reviews(
            reviewer=self.manifest["authorship"]["responsible_human_author_ids"][0]
        )
        self.fill()
        self.save()
        report = inspect_session(
            self.root,
            "session.json",
            verify_kernel=True,
            key=self.key,
        )
        self.assertTrue(report["complete"])
        self.assertTrue(report["kernel_verified"])
        self.assertEqual(
            report["independent_review"]["status"],
            "disabled-by-policy",
        )
        self.assertEqual(
            report["independent_review"]["assurance"],
            "substantive-reviews-without-independent-assurance",
        )
        self.assertFalse(report["independent_review"]["enabled"])
        self.assertIn("single-actor", report["independent_review"]["reason"])

    def test_disabled_policy_does_not_bypass_substantive_reviews(self):
        self.manifest["independent_review_policy"] = {
            "enabled": False,
            "reason": "Synthetic self-review is explicitly selected.",
        }
        self.rebind_reviews(
            reviewer=self.manifest["authorship"]["responsible_human_author_ids"][0]
        )
        review_path = self.root / "coverage.json"
        review = json.loads(review_path.read_text(encoding="utf-8"))
        review["decision"] = "revise"
        review_path.write_bytes(canonical_json(review))
        for artifact in self.manifest["artifacts"]:
            if artifact["id"] == "coverage":
                artifact["sha256"] = sha256_file(review_path)
                break
        self.write_manifest(self.manifest)
        self.state["outcome_manifest_sha256"] = sha256_file(
            self.root / "outcome.json"
        )
        gaps = outcome(self.root, "outcome.json")[3]
        self.assertIn("readiness:coverage", gaps)

    def test_disabled_policy_does_not_relax_reader_independence(self):
        self.manifest["independent_review_policy"] = {
            "enabled": False,
            "reason": "Synthetic self-review is explicitly selected.",
        }
        self.rebind_reviews(
            reviewer=self.manifest["authorship"]["responsible_human_author_ids"][0]
        )
        self.fill()
        self.state["events"][1]["independent"] = False
        self.save()
        report = inspect_session(self.root, "session.json")
        failed = self.state["events"][1]
        self.assertIn(
            f"mastery:{failed['item_id']}:{failed['dimension']}",
            report["gaps"],
        )
        self.assertEqual(
            report["independent_review"]["status"],
            "disabled-by-policy",
        )

    def test_missing_authorship_contract_or_review_requires_reconciliation(self):
        missing_contract = copy.deepcopy(self.manifest)
        del missing_contract["authorship"]
        self.write_manifest(missing_contract)
        with self.assertRaisesRegex(ValidationError, "authorship contract"):
            outcome(self.root, "outcome.json")

        missing_review = copy.deepcopy(self.manifest)
        del missing_review["reviews"]["authorship"]
        self.write_manifest(missing_review)
        with self.assertRaisesRegex(ValidationError, "authorship review"):
            outcome(self.root, "outcome.json")

    def test_authorship_disclosure_must_bind_exact_source_and_citations(self):
        missing_responsibility = copy.deepcopy(self.manifest)
        del missing_responsibility["authorship"]["human_responsibility_statement"]
        self.write_manifest(missing_responsibility)
        with self.assertRaisesRegex(ValidationError, "responsibility statement"):
            outcome(self.root, "outcome.json")

        cases = (
            (
                "human_responsibility_statement",
                "A different responsibility statement.",
                "exact part",
            ),
            (
                "disclosure_excerpt",
                self.disclosure + " Drifted text.",
                "missing or drifted",
            ),
            (
                "proof_engine_citation_keys",
                ["missing-method-key"],
                "citation key",
            ),
        )
        for field, value, message in cases:
            with self.subTest(field=field):
                changed = copy.deepcopy(self.manifest)
                changed["authorship"][field] = value
                self.write_manifest(changed)
                with self.assertRaisesRegex(ValidationError, message):
                    outcome(self.root, "outcome.json")

    def test_outcome_rejects_stamp_elsewhere_in_disclosure_text_carrier_without_rerun(self):
        source = self.root / "paper-disclosure.md"
        source.write_text(
            source.read_text(encoding="utf-8") + "\n\nGenerated by Codex\n",
            encoding="utf-8",
        )
        changed = copy.deepcopy(self.manifest)
        for artifact in changed["artifacts"]:
            if artifact["id"] == "paper-disclosure":
                artifact["sha256"] = sha256_file(source)
                break
        self.write_manifest(changed)
        self.state["outcome_manifest_sha256"] = sha256_file(
            self.root / "outcome.json"
        )
        self.save()
        before = (self.root / "run-count.txt").read_text()
        with self.assertRaisesRegex(ValidationError, "ai-generation-stamp"):
            inspect_session(
                self.root,
                "session.json",
                verify_kernel=True,
                key=self.key,
            )
        self.assertEqual((self.root / "run-count.txt").read_text(), before)

    def test_stamp_in_another_bound_manuscript_source_is_rejected_without_rerun(self):
        extra = self.root / "extra.tex"
        extra.write_text("Extra chapter\n% Generated by Codex\n", encoding="utf-8")
        changed = copy.deepcopy(self.manifest)
        changed["artifacts"].append({
            "id": "extra-chapter", "role": "manuscript-source",
            "path": "extra.tex", "sha256": sha256_file(extra),
        })
        self.write_manifest(changed)
        self.state["outcome_manifest_sha256"] = sha256_file(self.root / "outcome.json")
        self.save()
        before = (self.root / "run-count.txt").read_text()
        with self.assertRaisesRegex(ValidationError, "extra-chapter: ai-generation-stamp"):
            inspect_session(self.root, "session.json", verify_kernel=True, key=self.key)
        self.assertEqual((self.root / "run-count.txt").read_text(), before)

    def test_authorship_review_hash_blocks_metadata_drift(self):
        changed = copy.deepcopy(self.manifest)
        changed["authorship"]["responsible_human_author_ids"].append(
            "opaque-human-fixture-08"
        )
        self.write_manifest(changed)
        self.assertIn(
            "readiness:authorship",
            outcome(self.root, "outcome.json")[3],
        )

    def test_agent_component_cannot_fill_human_author_position(self):
        changed = copy.deepcopy(self.manifest)
        changed["authorship"]["responsible_human_author_ids"] = ["OpenAI Codex"]
        self.write_manifest(changed)
        with self.assertRaisesRegex(ValidationError, "cannot occupy"):
            outcome(self.root, "outcome.json")

    def test_disclosure_source_drift_is_rejected(self):
        (self.root / "paper-disclosure.md").write_text(
            "Synthetic paper with the disclosure removed.", encoding="utf-8"
        )
        with self.assertRaisesRegex(ValidationError, "missing or drifted"):
            outcome(self.root, "outcome.json")

    def test_reject_tampering_and_input_drift_without_rerun(self):
        receipt = self.root / "test-kernel-audit.json"
        original = receipt.read_bytes()
        changed = json.loads(original)
        changed["execution"]["exit_code"] = 3
        receipt.write_bytes(canonical_json(changed))
        with self.assertRaisesRegex(ValidationError, "signature"):
            verify_verification_receipt(self.root, self.policy.name, key_path=self.key)
        receipt.write_bytes(original)
        (self.root / "checker.py").write_text("raise RuntimeError()", encoding="utf-8")
        with self.assertRaisesRegex(ValidationError, "input bytes"):
            verify_verification_receipt(self.root, self.policy.name, key_path=self.key)
        self.assertEqual((self.root / "run-count.txt").read_text(), "1")

    def test_trusted_key_required_and_head_bound(self):
        with patch.dict("os.environ", {"PROOF_ENGINE_VERIFICATION_KEY": ""}):
            with self.assertRaisesRegex(ValidationError, "trusted verification key"):
                verify_verification_receipt(self.root, self.policy.name)
        subprocess.run(["git", "commit", "--allow-empty", "-qm", "later"], cwd=self.root, check=True)
        with self.assertRaisesRegex(ValidationError, "Git HEAD"):
            verify_verification_receipt(self.root, self.policy.name, key_path=self.key)

    def test_all_dimensions_and_signature_required_without_rerunning(self):
        self.fill(); self.save()
        self.assertFalse(inspect_session(self.root, "session.json")["complete"])
        before = (self.root / "run-count.txt").read_text()
        result = inspect_session(self.root, "session.json", verify_kernel=True, key=self.key)
        self.assertTrue(result["complete"])
        self.assertEqual((self.root / "run-count.txt").read_text(), before)

    def test_kernel_receipt_must_cover_every_bound_formal_dependency(self):
        dependency = self.root / "parent-combination.txt"
        dependency.write_text(
            "Synthetic parent composition dependency\n",
            encoding="utf-8",
        )
        self.manifest["artifacts"].append(
            {
                "id": "parent-combination",
                "role": "formal-source",
                "path": dependency.name,
                "sha256": sha256_file(dependency),
            }
        )
        self.rebind_reviews()
        self.fill()
        self.save()
        before = (self.root / "run-count.txt").read_text()
        with self.assertRaisesRegex(
            ValidationError,
            "does not cover every bound formal source",
        ):
            inspect_session(
                self.root,
                "session.json",
                verify_kernel=True,
                key=self.key,
            )
        self.assertEqual((self.root / "run-count.txt").read_text(), before)

    def test_latest_failure_and_new_event_reopen_old_pass(self):
        self.fill()
        failed = copy.deepcopy(self.state["events"][1]); failed.update(id="later-failure", assessment="revise", gaps=["Missing hypothesis"])
        self.state["events"].append(failed); self.save()
        report = inspect_session(self.root, "session.json")
        self.assertIn(f"mastery:{failed['item_id']}:{failed['dimension']}", report["gaps"])
        self.assertIn("final-cross-item-audit", report["gaps"])

    def test_assisted_or_disclosed_answer_cannot_pass(self):
        self.fill(); self.state["events"][1]["solution_shown"] = True; self.save()
        self.assertFalse(inspect_session(self.root, "session.json")["evidence_complete"])

    def test_untaught_item_cannot_be_audited(self):
        self.fill(); self.state["events"] = self.state["events"][1:]; self.save()
        with self.assertRaisesRegex(ValidationError, "precede instruction"):
            inspect_session(self.root, "session.json")

    def test_manifest_drift_requires_reconciliation(self):
        self.fill(); self.save()
        (self.root / "outcome.json").write_text("{}")
        with self.assertRaisesRegex(ValidationError, "Outcome changed"):
            inspect_session(self.root, "session.json")

    def test_rebinding_manifest_hash_cannot_reuse_old_mastery(self):
        self.fill()
        changed = copy.deepcopy(self.manifest)
        changed["outcome_id"] = "synthetic-outcome-revised"
        (self.root / "outcome.json").write_bytes(canonical_json(changed))
        self.state["outcome_manifest_sha256"] = sha256_file(self.root / "outcome.json")
        self.save()
        with self.assertRaisesRegex(ValidationError, "not bound to the current outcome"):
            inspect_session(self.root, "session.json")

    def test_background_and_interactive_html_are_completion_evidence(self):
        self.fill()
        self.state["background"] = {}
        self.state["learning_artifacts"] = []
        self.state["interaction_review"] = {}
        self.state["events"][0]["artifact_ids"] = []
        self.save()
        gaps = inspect_session(self.root, "session.json")["gaps"]
        self.assertIn("reader-background", gaps)
        self.assertIn("interactive-html", gaps)
        self.assertIn("interactive-html-review", gaps)

    def test_open_questions_block_final_completion(self):
        self.fill(); self.state["open_questions"] = ["A remaining reader question"]
        self.save()
        self.assertIn("unresolved-questions", inspect_session(self.root, "session.json")["gaps"])

    def test_revision_cannot_be_cleared_without_new_targeted_teaching(self):
        self.fill()
        failed = copy.deepcopy(self.state["events"][1])
        failed.update(id="failure", assessment="revise", gaps=["Missing hypothesis"])
        passed = copy.deepcopy(self.state["events"][1]); passed["id"] = "retry"
        self.state["events"].extend([failed, passed]); self.save()
        with self.assertRaisesRegex(ValidationError, "new targeted teaching"):
            inspect_session(self.root, "session.json")
        teaching = copy.deepcopy(self.state["events"][0]); teaching["id"] = "targeted-teaching"
        self.state["events"].insert(-1, teaching)
        self.state["events"][-1]["teaching_id"] = "targeted-teaching"
        self.save()
        result = inspect_session(self.root, "session.json")
        self.assertNotIn(f"mastery:{passed['item_id']}:{passed['dimension']}", result["gaps"])

    def test_unrelated_html_does_not_satisfy_teaching_use(self):
        self.fill(); self.state["events"][0]["artifact_ids"] = []; self.save()
        self.assertIn("interactive-html-not-used-in-teaching", inspect_session(self.root, "session.json")["gaps"])

    def test_completion_receipt_becomes_stale_after_reader_question(self):
        self.fill(); self.save()
        args = ["--project", str(self.root), "--session", "session.json", "--key", str(self.key)]
        with patch("builtins.print"):
            self.assertEqual(main(["complete", *args]), 0)
            self.assertEqual(main(["verify-completion", *args]), 0)
            self.state["open_questions"] = ["A new unresolved question"]
            self.save()
            self.assertEqual(main(["verify-completion", *args]), 1)
        self.assertEqual(inspect_session(self.root, "session.json")["completion_receipt"], "stale")

    def test_review_policy_change_invalidates_old_completion_receipt(self):
        self.fill()
        self.save()
        args = [
            "--project",
            str(self.root),
            "--session",
            "session.json",
            "--key",
            str(self.key),
        ]
        with patch("builtins.print"):
            self.assertEqual(main(["complete", *args]), 0)
        self.manifest["independent_review_policy"] = {
            "enabled": False,
            "reason": "The synthetic follow-up explicitly uses self-review.",
        }
        self.rebind_reviews(
            reviewer=self.manifest["authorship"]["responsible_human_author_ids"][0]
        )
        self.fill()
        self.save()
        report = inspect_session(self.root, "session.json")
        self.assertEqual(report["completion_receipt"], "stale")
        self.assertEqual(
            report["independent_review"]["status"],
            "disabled-by-policy",
        )

    def test_init_checks_the_current_kernel_receipt_before_creating_a_session(self):
        args = [
            "init", "--project", str(self.root), "--session", "first-session.json",
            "--reader", "test-reader", "--outcome", "outcome.json",
        ]
        key_file = self.root / "untrusted.key"
        key_file.write_bytes(b"incorrect verification key used only by this test")
        with patch("builtins.print"):
            self.assertEqual(main([*args, "--key", str(key_file)]), 2)
        self.assertFalse((self.root / "first-session.json").exists())
        with patch("builtins.print"):
            self.assertEqual(main([*args, "--key", str(self.key)]), 0)
        self.assertTrue((self.root / "first-session.json").is_file())
        self.assertEqual((self.root / "run-count.txt").read_text(), "1")

    def test_signed_receipt_without_lean_source_cannot_start_a_session(self):
        formal = next(artifact for artifact in self.artifacts if artifact["id"] == "formal")
        formal["path"] = "checker.py"
        formal["sha256"] = sha256_file(self.root / "checker.py")
        self.rebind_reviews()
        with patch("builtins.print") as output:
            self.assertEqual(main([
                "init", "--project", str(self.root), "--session", "first-session.json",
                "--reader", "test-reader", "--outcome", "outcome.json", "--key", str(self.key),
            ]), 2)
        self.assertIn("requires the corresponding Lean source", output.call_args.args[0])
        self.assertFalse((self.root / "first-session.json").exists())

    def test_first_project_init_requires_current_human_endpoint_judgments(self):
        session = self.root / "first-project.json"
        args = [
            "init", "--project", str(self.root), "--session", session.name,
            "--reader", "reader", "--outcome", "outcome.json", "--key", str(self.key),
            "--require-human-endpoint-review",
        ]
        with patch("builtins.print") as output:
            self.assertEqual(main(args), 2)
        self.assertIn("requires a persistent human endpoint review policy", output.call_args.args[0])
        self.assertFalse(session.exists())
        self.manifest["entry_policy"] = {"human_endpoint_review_required": True}
        self.write_manifest(self.manifest)
        with patch("builtins.print") as output:
            self.assertEqual(main(args[:-1]), 2)
        self.assertIn("requires human endpoint review", output.call_args.args[0])
        self.assertFalse(session.exists())

        review = {
            "reviewer_kind": "human",
            "reviewer_id": "synthetic-human-reviewer",
            "artifact_hashes": {
                artifact["id"]: artifact["sha256"] for artifact in self.artifacts
                if artifact["role"] not in {"review", "inventory"}
            },
            "endpoints": [{
                "lean_declaration": "Example.literalTheorem",
                "paper_locators": ["Theorem 1", "Corollary 2 restatement"],
                "decision": "match",
                "human_observation": "Synthetic observation for the structural test only.",
            }],
        }
        self.manifest["human_endpoint_review"] = review
        self.write_manifest(self.manifest)
        valid = copy.deepcopy(review)
        failures = (
            ({"reviewer_kind": "agent"}, "requires a declared human"),
            ({"artifact_hashes": {}}, "does not match the current paper and proof"),
            ({"endpoints": []}, "must cover every exact kernel endpoint"),
            ({"endpoints": valid["endpoints"] * 2}, "duplicate or an unresolved judgment"),
            ({"endpoints": [{**valid["endpoints"][0], "decision": "uncertain"}]},
             "duplicate or an unresolved judgment"),
        )
        for updated, message in failures:
            with self.subTest(message=message):
                self.manifest["human_endpoint_review"] = {**valid, **updated}
                self.write_manifest(self.manifest)
                with patch("builtins.print") as output:
                    self.assertEqual(main(args), 2)
                self.assertIn(message, output.call_args.args[0])
                self.assertFalse(session.exists())
        self.manifest["human_endpoint_review"] = valid
        self.write_manifest(self.manifest)
        with patch("builtins.print"):
            self.assertEqual(main(args), 0)
        self.assertTrue(session.is_file())
        learned = inspect_session(self.root, session.name)
        self.assertEqual(learned["human_endpoint_review"]["status"], "declared-human-review-recorded")
        self.assertTrue(learned["human_endpoint_review"]["required"])
        self.assertEqual((self.root / "run-count.txt").read_text(), "1")

        manuscript = next(a for a in self.artifacts if a["id"] == "paper-disclosure")
        source = self.root / manuscript["path"]
        source.write_bytes(source.read_bytes() + b"\n\nUpdated draft.\n")
        manuscript["sha256"] = sha256_file(source)
        self.rebind_reviews()
        later = self.root / "after-draft-change.json"
        args[args.index("--session") + 1] = later.name
        with patch("builtins.print") as output:
            self.assertEqual(main(args), 2)
        self.assertIn("does not match the current paper and proof", output.call_args.args[0])
        self.assertFalse(later.exists())

    def test_init_refuses_to_overwrite_and_complete_writes_bound_receipt(self):
        self.fill(); self.save()
        with patch("builtins.print"):
            self.assertEqual(main(["init", "--project", str(self.root), "--session", "session.json", "--reader", "new", "--outcome", "outcome.json"]), 2)
            self.assertEqual(main(["complete", "--project", str(self.root), "--session", "session.json", "--key", str(self.key)]), 0)
        receipt = json.loads((self.root / "session.completion.json").read_text())
        self.assertEqual(receipt["session_sha256"], sha256_file(self.root / "session.json"))
        self.assertTrue(receipt["kernel_verified"])
        self.assertEqual(
            receipt["independent_review"]["assurance"],
            "independent-review-recorded",
        )
        self.assertEqual(receipt["completion_receipt"], "current")


if __name__ == "__main__":
    unittest.main()
