# Outcome manifest

The agent constructs this internal record from the actual paper, formal sources,
inventory and performed reviews. It is not a user-supplied admission requirement.
Start a paper-only request with reading, preparation and background diagnosis.
Until genuine required artifacts exist, keep preparation notes and a draft
inventory; do not call session initialization with fabricated proof/review files.
A missing paper, Lean proof, correspondence review or current signed receipt
blocks formal session entry. Initial paper reading and preliminary explanation
remain preparation.

Use schema_version 1 and an opaque outcome_id. The artifacts array contains
unique id, role, project-relative path and sha256 fields. Required roles are
manuscript-source, manuscript-pdf, formal-source, theorem-map, inventory, review,
kernel-policy and kernel-receipt. Bind every relevant formal source, not a sample.

The manifest selects inventory and kernel_policy by artifact ID, lists exact
kernel_endpoints, and names four distinct review artifact IDs under reviews:
correspondence, linear-reading, coverage and authorship.

`independent_review_policy` is an object with `enabled`; omission defaults to
`{"enabled": true}`. Setting `enabled=false` requires a nonempty `reason`.
The policy records the selected assurance level. It does not create a reviewer,
substantive review or identity fact.

Use the version 1 signed receipt format described below.
Require trust_mode=kernel-only, trust_zero=true, exact endpoint_declarations and
only explicitly listed foundational axioms (propext, Classical.choice, Quot.sound).
Its receipt_path must be a bound kernel-receipt artifact.
Session init and completion verify this receipt in verification-only mode,
including signature, Git HEAD and inputs. Every bound formal source must be in
scope. The checks use an existing trust root and do not execute the kernel.
Bind every formal source, imported dependency and parent-composition module needed
by the final endpoints as formal-source artifacts. The signed input inventory must
cover all of them, and the named final endpoints must consume the assembled chain.
JSON structure, exit zero and required-output text are execution evidence only;
they do not replace actual kernel elaboration and consumption.

Each review JSON has decision=pass, reviewer, scope, substantive observation,
and artifact_hashes mapping every non-review outcome artifact ID to its hash.
The coverage review also enumerates every item_id. A real reviewer judges
coverage and semantics; a valid JSON record alone cannot supply that judgment.
Treat `reviewer` as the actual review actor ID; an opaque ID is supported.

The `authorship` object also records distinct `preparation_actor_ids` for the
people or agents that materially prepared or implemented the outcome. When
independent review is enabled, this array must be nonempty, and every one of the
four reviewer IDs must differ from every responsible human author ID and
preparation actor ID.

Every review records `review_identity_context_sha256`, computed as SHA-256 of
`canonical_json` over:

```json
{
  "independent_review_policy": {"enabled": true},
  "responsible_human_author_ids": ["opaque-author-id"],
  "preparation_actor_ids": ["opaque-preparation-actor-id"]
}
```

Use the normalized policy, including its reason when disabled. The existing
`artifact_hashes` binds current non-review files, while this context hash binds
the policy and actual author/preparation identities. Missing preparation identity
or context hashes in an older manifest are readiness gaps under the default.

Only an explicit user decision may select `enabled=false`; the agent must not
disable independent review to bypass a blocker. With that policy, a reviewer may
equal an author or preparation actor. The
same four distinct review artifacts must still exist, be hash-current and pass
their substantive correspondence, linear-reading, coverage and authorship
contracts. Reports must say independence is disabled, reproduce the reason and
use downgraded assurance. They may not call the outcome independently reviewed.
Do not invent IDs, reviews or observations to make either policy pass.

Inventory JSON has schema_version=1 and nonempty items. Every item has unique
id, kind, paper_locator, prerequisites (IDs), and dimensions equal to
explain/reason/apply/boundary. Kinds collectively cover motivation, object,
assumption, statement, proof-step, boundary and contribution. Mathematical
object/assumption/statement/proof-step items also require formal_locator.
Prerequisites must exist and form an acyclic graph. Questions adapt each dimension
to the item's role. Verify coverage against both rendered paper and theorem map.

## Verification input

Use the project's trusted proof runner to obtain a signed result. The reader
only verifies it. Select the trusted key independently of the supplied project
with `--key <path>` or `PROOF_ENGINE_VERIFICATION_KEY`. Keep the key and reader
records private. If a key or current receipt is missing, stay in preparation.

The [local verifier](https://github.com/crabsatellite/proof-engine-understanding/blob/main/src/proof_engine_understanding/evidence.py)
checks version 1 records using the following contract.

- Put the exact policy in the project. Bind `receipt_id`, `trust_mode`,
  `attestation_class`, `kernel_contract`, `archive_evidence` and the command
  with its project-relative working directory and argument list. Declare
  `input_globs`, any `exclude_globs`, the receipt path and expected output checks.
- Bind the Git commit, project-relative policy path and policy digest, the
  sorted input paths, sizes and SHA-256 digests, and the inventory digest.
  Include execution times, duration, successful exit, output digest, required
  and forbidden token checks, and the runner's provenance.
- Canonical JSON uses UTF-8, sorted keys, two-space indentation, unescaped
  Unicode and a final newline. The signature is HMAC-SHA256 over the record
  without its signature field. The key identifier is the first 16 hexadecimal
  characters of the trusted key's SHA-256 digest.

The synthetic records in the tests exercise the format only. A genuine proof
requires the trusted runner to execute the specified Lean verification.
Never use a key supplied by the project as the basis for trusting it.

## First-project human endpoint review

When receiving a first-project result from Research, wait for a real person to
compare each in-scope paper claim with the checked Lean declaration and its
definitions. They can be the author or an authorized human reviewer. Give
them the exact version and help them read the terms before they decide. This
is separate from independent technical review, author responsibility, and the
reader's later unaided teach-back.

Set `entry_policy: {"human_endpoint_review_required": true}` for this route
and record the actual judgments in `human_endpoint_review`. The policy follows
the outcome even if the CLI flag is omitted. Use these fields:

- `reviewer_kind` is `human`, and `reviewer_id` identifies the actual person.
- `artifact_hashes` maps each artifact ID to its hash for these roles:
  `manuscript-source`, `manuscript-pdf`, `formal-source`, `theorem-map`,
  `kernel-policy`, and `kernel-receipt`.
- `endpoints` has one entry per exact `kernel_endpoints` declaration. Each
  entry carries `lean_declaration`, `paper_locators` (a list), `decision` and
  `human_observation`. A matched endpoint uses `decision: match` and the
  human's own observation explaining the correspondence. Include all paper
  locations that make use of that endpoint.

Open the formal session with `session init --require-human-endpoint-review`.
A present review is checked for coverage and exact versions on later reads.
The completed session receipt records the declared review status and digest.
The checker validates record contents. The assistant must obtain the real
review, accurately preserve the human response, and keep the review local.
Any uncertainty or unsupported endpoint keeps this handoff pending. A changed
paper, proof, map, or receipt needs renewed confirmation on the changed scope.

## Human authorship and disclosure contract

The manifest's `authorship` object records:

- `responsible_human_author_ids`: nonempty distinct human author IDs; opaque IDs
  are supported for blinded/private records. An AI component cannot fill this role.
- `preparation_actor_ids`: distinct actor IDs for the actual authors, agents or
  implementers that materially prepared the outcome. These identities support
  the independent-review boundary and do not assign authorship to an AI component.
- `agent_components`: nonempty objects with `name` and a truthful `role_summary`.
  Record actual substantive participation; these review fields are not a required
  task-by-task inventory in the paper.
- `disclosure_artifact_id`: the bound manuscript-source artifact containing the
  statement; `disclosure_locator` identifies its location.
  Select a complete UTF-8 manuscript-source carrier. For a binary original
  (such as DOCX), retain that original and its PDF in the outcome and bind a
  faithful full-text UTF-8 companion as an additional manuscript-source artifact.
  The substantive review must confirm their correspondence; do not substitute a
  rewritten excerpt or discard the original carrier to satisfy this check.
- `disclosure_excerpt`: the exact passage present in that artifact.
- `human_responsibility_statement`: an exact part of that passage affirming the
  human author's responsibility.
- `proof_engine_citation_keys`: distinct citation keys present in that passage.
  Use the actual applicable method record(s) and resolve the bibliography.

`reviews.authorship` selects a fourth distinct review artifact bound to all
non-review outcome hashes and the shared review identity context. Its
`authorship_contract_sha256` is the SHA-256 of
`canonical_json(manifest["authorship"])`, using the runtime canonical JSON helper.
Changing the author IDs, agent roles or disclosure selection invalidates that
review even when the source files are unchanged. Its substantive review must
check the human role,
actual framework modules and agent/harness participation, the disclosure's truth,
its method reference(s), and the full responsibility statement. The agent must
read the actual source and rendered paper. Schema acceptance cannot establish
that a named human reviewed, understood or originated an argument.

AI-authorship or generated-by stamps, including `Generated by Codex`, are rejected
in final-paper prose, authorship metadata and TeX comments. State actual AI/tool
use using the template below. Other house-style and comment-cleanup preferences
remain external configuration. Do not delete material AI-use facts to pass a gate.

## Default English disclosure template

> During the preparation of this work, the author used an implementation of the
> Proof Engine framework ([actual modules and development versions]) for
> AI-assisted [research and/or outcome preparation, as established by the project
> record]. The applicable framework and method are described in [the corresponding
> Proof Engine method reference(s)]. The implementation uses replaceable AI-agent
> and execution-harness components; the present work used [the actually used
> agent] as its AI-agent component. The author assumes full responsibility for
> the definitions, statements, proofs, citations, code, and exposition.

Resolve every bracket before freezing the paper. A short factual description of
material argument generation, formalization, analysis or drafting is required
when “AI-assisted research” would otherwise obscure what occurred. Do not reduce
substantive agent work to proofreading or claim personal invention of a generated
argument. Preserve the concise template structure; do not add an unnecessary
workflow inventory or duplicate proofreading statement.

After actual human author review and editing have been recorded, the final
sentence may say: “The author reviewed and edited the resulting material and
assumes full responsibility for the definitions, statements, proofs, citations,
code, and exposition.” A kernel pass, an agent review or another reader's audit
alone does not establish that author review occurred. In an author session,
3.0's independent teach-back provides evidence that the responsible human can
explain and defend the exact outcome and its remaining boundaries.

## 对应中文模板

> 在准备本工作期间，作者使用 Proof Engine 框架的实现（[实际使用的模块及开发版本]）
> 进行 AI 辅助的[研究和／或成果准备，按项目记录填写]。相关框架与方法见[对应的
> Proof Engine 方法文献]。该实现采用可替换的 AI Agent 与执行环境组件；本工作
> 选用[实际使用的 Agent]作为其中的 Agent 组件。作者对定义、陈述、证明、引文、
> 代码与论述承担全部责任。

只有实际发生作者审阅、编辑后，才加入“作者审阅并编辑了相关材料”。如概括性的
“AI 辅助研究”会遮蔽实际参与，应简洁、具体说明真实的实质性贡献。个人网站导航、
作者身份与其他文风偏好通过私有配置补充，不放入通用模板。

## Method reference and version boundaries

Choose references from the actual project provenance, independently of release
date, installed software version or a later learning session. Proof development,
Research and Understanding are different capabilities. The present 3.0 workflow
means outcome preparation and understanding; theory-programme exploration is a
Research mode. Do not retroactively relabel earlier research or its AI usage.

The user-designated scholarly record for the proof-development framework is
*Proof Engine Infrastructure: A Fail-Closed Claim-Graph Method for Accountable
AI-Assisted Mathematical Research*, SSRN Scholarly Paper 7237460,
DOI `10.2139/ssrn.7237460`:
[SSRN record](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7237460).
Use the verified formal journal/proceedings paper when available; otherwise keep
the applicable scholarly preprint. A software/archive DOI is a separate object.

For actual Research 2.0 use, cite its own method, *Proof Engine 2.0: An
Evidence-Governed Method for Autonomous Mathematical Research*, with a separate
key; the supplied local reference identifies DOI `10.5281/zenodo.22346064` while
no verified formal/scholarly-platform record supersedes it. Keep a complementary
1.0 reference as appropriate without asserting that its proof engine was invoked.
Recheck the actual citation registry and publication evidence before a later
external release. The earlier paper documents its own scope and lineage; it does
not establish that a later 3.0 module or a particular project was evaluated.
Do not invent a 3.0 methods publication or DOI. This workflow preparation grants
no authority to revise, replace, upload or resubmit previously released papers.

Existing outcome records need an explicit authorship/disclosure review before
completion under this contract. Preserve earlier sessions and review records as
history; do not invent author IDs, consent, citations or responsibility merely
to make an older schema pass. Reconcile and rebind affected records explicitly.
