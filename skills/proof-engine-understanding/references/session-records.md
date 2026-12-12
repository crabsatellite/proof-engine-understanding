# Local session evidence

The checker validates structure, hashes and coverage. It is neither an AI grader
nor a mathematical prover. Do not publish a session or fabricate its evidence.

The agent prepares the outcome format in [outcome requirements](outcome.md).
For first use with only a paper, follow the workflow's entry/preparation stage:
read the source, interview the reader and keep preparation notes and a draft
inventory. The reader need not provide a manifest or an earlier Proof Engine
handoff. Missing required artifacts means the agent has preparation work to do;
it must not fabricate files or mark provisional teaching as mastered.

Session fields: schema_version=1, opaque reader_id, outcome_manifest (relative
path), outcome_manifest_sha256, background, learning_artifacts,
interaction_review, events, open_questions and final_audit.
Init checks manuscript and Lean proof readiness, verifies the signed kernel receipt
against exact inputs, and produces an empty incomplete
reader record; it refuses an existing session path. It does not bootstrap a
paper-only request or generate formalization, reviews or signed receipts. For
the first-project route, add `--require-human-endpoint-review` and follow the
[human endpoint review contract](outcome.md#first-project-human-endpoint-review).

Background records language, goal, an observation based on the reader's answers,
and nonempty paper-specific probes. Each probe keeps its prompt, raw response and
one of can-use/recognize/unfamiliar. Self-report selects the route; it does not
earn mastery.

Learning artifacts have unique id, role, project-relative path and sha256.
Supported roles are interactive-html, supporting-source, visual and worksheet.
Completion needs at least one bound interactive HTML artifact. The interaction
review binds all HTML hashes and records a substantive observation plus
headless=true, muted=true, input_isolated=true and clipboard_unchanged=true.

Events are ordered and have unique id values:
- A teach event has type=teach, item_ids, artifact_ids and observation of what
  was explained. It binds the current outcome hash, inventory hash and exact
  fingerprint of every taught inventory item.
- An audit event has type=audit, item_id, dimension, teaching_id referencing an
  earlier teaching event covering that item, question, raw answer, assessor,
  rationale, assessment=pass|revise, gaps, independent, fresh_task and
  solution_shown. It binds the current outcome and exact item fingerprint.

Only a pass with independent=true, fresh_task=true, solution_shown=false and no
gaps earns a dimension. The latest audit controls its item/dimension. Teaching
alone earns no pass. Do not ask an item before its prerequisites are established;
the agent audits that teaching judgment.

Final audit has every item_id, event_count equal to the current event count,
last_event_id, the current outcome and inventory hashes, question, raw answer,
assessor, rationale, assessment=pass, independent=true, fresh_task=true,
solution_shown=false and gaps=[]. Any later event invalidates it.
All open_questions must be resolved, then removed to history before completion.

Commands:

```text
python <skill>/scripts/understanding_session.py init --project <project> --outcome <manifest> --session <path> --reader reader-1
python <skill>/scripts/understanding_session.py check --project <project> --session <path>
python <skill>/scripts/understanding_session.py complete --project <project> --session <path>
```

For a source checkout, add `--runtime <understanding-src>`. To select an
optional local profile, set `PROOF_ENGINE_UNDERSTANDING_CONFIG` to its path.
The default file is `~/.config/proof-engine/understanding.private.json`.
It accepts `schema_version: 1`, an optional `runtime.path` and an optional
`instructions` object with lists of local paths for writing or review.

Use `--key <existing-key>` or `PROOF_ENGINE_VERIFICATION_KEY` for init,
complete and verify-completion. The checker never creates or prints keys and
never executes a proof command. See [verification input](outcome.md#verification-input).

Check reports evidence_complete separately from kernel_verified and complete.
Complete verifies the existing signed kernel receipt and emits a local
.completion.json receipt only when all conditions hold. A changed manifest blocks
old mastery even if somebody only edits the session's top-level manifest hash.
Reconciliation preserves earlier evidence as history and creates newly bound
teaching and audits for every affected item.

Check and completion receipts also report `independent_review` separately from
`kernel_verified`. With the default policy, it records whether current review
records have the required independent identity context; actual identity and
substantive judgment still require real-world review. With an explicitly disabled
policy, it reports `disabled-by-policy`, the nonempty reason and
`substantive-reviews-without-independent-assurance`. Policy changes alter the
outcome manifest hash and invalidate an old completion receipt.

The outcome review policy never changes an audit event's `independent` field.
Reader answers and the final cross-item audit still require independent, fresh
responses with no solution shown, even when outcome review independence is
disabled.

A revise assessment requires a later targeted teach event before a new pass for
that item/dimension. At least one interactive HTML artifact must be referenced by
an actual teaching event; unrelated HTML cannot complete the teaching contract.

Use verify-completion with the same arguments to validate an existing completion
receipt against the current session, outcome and signed kernel receipt. Check
reports missing/stale/invalid/matching-session-unverified; only verification can
report current. Preserve old receipts as historical evidence; a file's presence
alone does not establish current completion.
