# Proof Engine 3.0 — understand the outcome

Proof Engine 3.0 provides outcome preparation and demonstrated reader understanding
to independently installed Paper Infrastructure and Research components.
Proof Engine Understanding owns this outcome/session workflow and consumes
Paper Infrastructure's shared paper and signed-verification services.
Major-theory exploration is a Research mode.
Starting this workflow authorizes no publication or cleanup.

## Entry: a paper or result project

The reader may supply a PDF, manuscript source, an accessible paper link or an
existing result project. An earlier Proof Engine run and its handoff files are
optional. The agent locates and reads the material, establishes its exact scope,
and creates the preparation records, learning inventory and outcome manifest.
Do not require the reader to write or fetch a manifest before starting.

When no manifest exists, start outcome preparation and the reader-background
interview. Record missing formalization, reviews or receipts as real preparation
gaps and work on them. Bounded provisional teaching may use the available paper;
it does not establish kernel verification or earn reader mastery. Missing access
to the actual paper or a necessary tool needs a specific explanation and request
for that source/access, not a request for internal bookkeeping files.

`session init --outcome` consumes an agent-prepared, hash-bound outcome. It is
used after genuine required artifacts exist. Before that point, keep preparation
notes, a draft inventory and raw reader questions in permitted project locations.
Do not invent sources, reviews, receipts or pass records to enter the checker.
After preparation, bind the outcome and perform the current teaching and fresh
audits required below. The final completion contract is unchanged.

## Gate for formal 3.0 entry

Open the formal session only after the outcome contains a readable paper or draft
and the matching Lean Kernel-Only proof, with a current signed receipt and
passing correspondence and readiness reviews. Paper-only input starts the
preparation phase. Any explanation during that phase remains preliminary and is
recorded outside the formal reader session.

For a first-project handoff, separately record the real human's review of every
in-scope endpoint and use `session init --require-human-endpoint-review`.
The assistant prepares the comparison and helps the person learn how to verify
it. A reviewing agent can check or replay independently and can report what it
found. The human's judgment and the reader's subsequent teach-back each require
actual participation.

## A. Prepare a trustworthy, readable outcome

Identify the original question, literal objects, hypotheses, quantifiers,
normalizations, endpoints and exact result. Iterate between the full paper and
its formalization. Preserve the paper's own objects and proof route.

Require kernel-only verification of every mathematical claim in scope: named
final consumers, an explicit foundational-axiom allowlist, no admitted proof,
unsupported project axiom or hidden literature premise. Reuse exact valid signed
receipts before any expensive run; changed checks use the existing execution
lease. Kernel acceptance, paper correspondence and reader mastery are separate.

Review correspondence in both directions, including carriers, guards, signs,
masks, multiplicities, limits and consumed bridges. Read the rendered paper from
page one: motivation, object construction, definitions, problem, theorem, proof
roadmap, complete proof and boundaries. Record and repair first stopping points.
A later definition cannot repair an earlier unexplained inference.

Freeze paper sources/PDF, formal sources, theorem map, complete learning
inventory, semantic correspondence review, linear-reading review, coverage review,
kernel policy and signed receipt in an outcome manifest.
A reviewer must substantively judge inventory completeness and correspondence;
a schema alone cannot do so. A host HMAC attests execution provenance; public
mathematical trust still needs inspectable and replayable proof sources.

Independent outcome review is enabled by default. Record the actual outcome
preparation actor IDs and bind each reviewer's actor ID to the current artifact,
authorship and policy hashes. Under the default, every correspondence,
linear-reading, coverage and authorship reviewer must be independent of the
responsible authors and preparation actors. An older manifest without preparation
identity is an explicit readiness gap.

After an explicit user decision, a project may set
`independent_review_policy.enabled=false` with a nonempty reason. The agent must
not disable review as a rescue or convenience measure. This permits self-review while retaining all four substantive
review records and their pass requirements. Reports and completion receipts must
state that independence was disabled and lower the review assurance. This policy
does not relax kernel-only verification, correspondence, linear reading, coverage,
authorship responsibility or any reader audit. Actor IDs, reviews and judgments
must come from actual events; writing plausible JSON cannot create them.

Name the responsible human authors (opaque IDs may be used in private or blinded
records) and the actual replaceable AI-agent and execution-harness components.
Final papers use a truthful tool-use statement and the applicable Proof Engine
method citation, following the disclosure template in the outcome requirements.
They do not use an AI authorship or generated-by stamp. The human author assumes
responsibility for definitions, statements, proofs, citations, code and exposition.
Record a distinct substantive authorship/disclosure review bound to the paper.

For an author session, the understanding audit demonstrates that the human can
independently explain and defend the result and its boundaries. Record actual
author review before claiming it. Preserve the historical record of AI/tool
participation and the actual framework modules used; a later understanding
session does not relabel earlier research or establish personal invention.

Provisional teaching may begin with clearly recorded preparation gaps. Full
3.0 completion requires readiness, including authorship and disclosure review.

## B. Understand the reader

Ask about background, goals and explanation language. Present a small list of
paper-specific keywords, representative formulas, constructions and algorithms.
Let the reader distinguish “can use”, “recognize” and “unfamiliar”.
Use self-report to choose an entry point, then observe actual explanations.

Before personalizing, inventory the full paper: motivation/problem, objects,
definitions, assumptions, statements, every load-bearing proof step, cited tools
at their needed interface, contribution, boundary cases and unresolved scope.
Bind paper locators and formal locators for mathematical claims. Record an acyclic
prerequisite graph. Personalization changes route and depth, not completion scope.
Use an opaque reader ID and keep answers local.

## C. Teach and interact

Construct a small concrete example before abstract criteria. Explain why the
object appears and what each symbol denotes. Distinguish definitions, conventions,
calculations and theorems. Introduce one conceptual operation per visual step.

Build focused HTML interactions for constructions, parameter changes, comparisons
and proof steps. Preserve actual objects, counts and valid ranges. A finite
simulation illustrates a theorem; it does not prove it.
The agent handles open questions and semantic assessment. A static “correct”
button cannot certify understanding. Browser checks must be headless, muted,
noninteractive and input-isolated.

Hash-bind the HTML and supporting source to the local session. Exercise the
actual interaction and record a reviewed headless-browser receipt. Generated
HTML without browser readback is intermediate work.

The reader can interrupt anywhere. Record the precise breakpoint, revisit missing
prerequisites and revise the explanation. Save HTML/source versions and progress.
After a taught unit, collect the reader's own explanation and a fresh application.
Do not reveal the answer first or test untaught prerequisites as established.

## D. Audit and repeat

Audit every required inventory item. Each needs explanation, reasoning,
independent application and boundary understanding, with tasks adapted to its role.
For a definition, reasoning can justify why an example qualifies; for a proof step
it must establish the implication under its actual hypotheses.

Separate teaching and assessment turns. Ask new questions before showing solutions.
Challenge definition/theorem confusion, sufficient/necessary confusion, omitted
assumptions, changed carriers and unconsumed bridges. Be demanding about reasoning
and respectful toward the reader.

Record question, raw answer, prior instruction, assistance, source-grounded
judgment, rationale, gaps and next action. An incomplete answer triggers targeted
teaching and a fresh attempt; a later pass must reference teaching after the failure. A later failure reopens an earlier pass. Assisted
work needs a later independent attempt.

If teaching exposes a paper or formalization defect, reopen preparation and
affected understanding claims. Repair the source and rebind; preserve old evidence
as history. Never invent a justification to protect an existing draft.

## Rescue and return

Classify a blocked run before changing it:

1. A mathematical-route failure means the proposed lemma, reduction or proof
   route did not establish the paper's exact target.
2. A semantic-contract error means a carrier, range, normalization, endpoint,
   dependency or manuscript/formal mapping is wrong or incomplete.
3. A tool-state failure means the intended faithful command was blocked by a
   stale cache, lease, process, environment or other execution state.

Preserve independently valid results and receipts, repair the smallest affected
route, contract or tool state, rerun the smallest exact check, and return to the
original target. Rescue may not disable verification, weaken or replace the
conclusion, reuse a stale hash, or carry old mastery across a changed outcome.
Whole-chain kernel evidence must cover the complete formal sources and
dependencies, including the parent composition consumed by the final endpoints.
A structural JSON record, command exit code or success token does not establish
a kernel proof.

## Completion

Completion is derived from all of the following:

- the bound outcome passes kernel-only, semantic correspondence and linear reading;
- the complete inventory has substantive coverage review;
- every item/dimension has a current independent pass with a reasoned assessment;
- no questions or gaps remain unresolved;
- a final cross-item audit connects the original problem, objects, precise result,
  full load-bearing proof chain and boundaries through the reader's own response.

The result is “this reader demonstrated the required understanding of this
version”. Unanswered questions and pauses remain incomplete. A changed outcome
requires explicit reconciliation and newly bound teaching and re-audits for
every affected item; changing only the session's manifest hash cannot preserve
old mastery.
The session checker checks evidence structure, hashes and coverage; the agent
must actually judge the mathematics and the reader's answers.
