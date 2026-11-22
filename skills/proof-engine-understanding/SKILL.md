---
name: proof-engine-understanding
description: Teach a verified mathematical result through adaptive explanations and independent reader teach-back. A formal session requires the paper draft and corresponding Lean Kernel-Only proof. Use for full-paper outcome understanding; question discovery and external publication use separate workflows.
---

# Proof Engine Understanding

Help a particular reader understand and apply a verified mathematical result.
Accept a PDF, manuscript source, accessible paper link, or existing project.
Ask only for the material or learning context you genuinely need. The agent
prepares missing inventory and evidence records. Inspect existing drafts, proof
sources, receipts and session records first. Reuse current evidence and resume
at the first unresolved gap for the user's requested learning goal.

## Before a formal 3.0 session

Require both a readable manuscript, which may be a draft, and a corresponding
Lean Kernel-Only proof. Verify exact statements, assumptions and dependencies,
the current signed receipt, and the outcome readiness reviews before `session
init`. Use Paper Infrastructure's verification-only receipt check first. Route
missing or stale evidence to its authorized run-or-reuse workflow. A PDF-only
request begins preparation. Preliminary explanations may proceed with the
verification gap visible outside the formal session.

For a first-project handoff, prepare paper locations, actual declarations and
their definitions side by side for a real person's review. Record each of their
own decisions in [the human endpoint contract](references/outcome.md#first-project-human-endpoint-review)
and use `session init --require-human-endpoint-review`. While that review is
pending, give only preparation or preliminary explanations.

In teaching, introduce technical detail when the reader needs it to follow an
inference or test a boundary. Ask them for their own answers. Open manifests,
commands and Skill mechanics only when relevant to their decision, an audit, or
a reproducibility request.

Read [the workflow](references/workflow.md), and follow the active phase. For a
continuation, reopen at the first evidence or learning gap.

## Local extensions

Run `python <skill>/scripts/profile.py status`. Installed runtimes are discovered
automatically. For source checkouts, select the Understanding source with
`--runtime <understanding-src>` and the Paper source with
`--paper-runtime <paper-src>`. The optional local Understanding profile selects
only its runtime; writing and review instructions continue to use Paper
Infrastructure's existing profile and default discovery.
Read relevant optional `writing` or `review` instruction paths before outcome
preparation. Public defaults contain no personal identity or house style.
Current user instructions take precedence over stored private instructions.
Keep the local profile, credentials and reader responses out of public exports.

## Prepare the outcome

Read [outcome requirements](references/outcome.md). Identify the exact original
problem and result. Produce or repair the full linear paper and its literal
formalization. Preserve definitions, assumptions, ranges, signs and consumers.
Require a kernel-only contract with explicit foundational axioms. Validate existing
signed receipts before expensive work; stale checks use the existing leased
run-or-reuse entrypoint. The session checker never runs a proof.
Require complete formal source and dependency coverage through the parent
composition consumed by the final endpoints. A schema, exit code or success token
cannot replace the actual kernel proof.

Review correspondence in both directions, and read the actual rendered paper
from page one. Call the existing paper-review capability or underlying tooling.
Use the tool-use disclosure template in the outcome requirements: identify the
actual Proof Engine methods and replaceable agent/harness components, cite the
applicable framework record, and identify the responsible human author(s).
Final papers reject AI authorship/generated-by stamps. Verify a separately bound
substantive authorship/disclosure review. Claim human review only when it occurred.
For an author session, the teach-back audit must establish the human's independent
understanding of the full result; keep actual AI participation accurately recorded.
Independent outcome review defaults on. Record actual preparation actor IDs and
require all four outcome reviewers to be independent of authors and preparation
actors. An explicit false policy needs a reason, permits self-review only with
lower assurance, and retains all substantive review and reader-audit requirements.
Only an explicit user decision may disable independent review; the agent must
not choose this as a rescue or convenience measure.

Freeze a substantively reviewed complete learning inventory and versioned outcome
manifest. Record incomplete preparation visibly: provisional teaching is allowed,
full completion waits. Do not silently narrow the user's full-paper goal.

## Diagnose and teach

Use the reader's demonstrated background, goals and language. If a prerequisite
is unclear and affects the route, use a short example or focused question.
Offer paper-specific keywords, formulas,
constructions and algorithms for familiarity self-report. Build the route from
the inventory's prerequisite graph. Change the route when the reader's
reasoning, prediction, or use of a term shows they have missed a step. Name
the idea in ordinary language and use one concrete example before returning
to notation. A degree or school level is context. Keep the user's tool setup
and bookkeeping on the assistant's side.

If targeted teaching still leaves a gap, preserve the verified outcome.
Offer a smaller supported lesson or prepare materials for another human
to work through it with the reader. Mark the original learning gap pending.

Follow [teaching and audit](references/teaching-and-audit.md). Construct objects
before abstract criteria, explain every new symbol, and distinguish definitions,
conventions, calculations and theorems. Generate focused, faithful HTML interactions.
The reader can interrupt anywhere; record the exact breakpoint and revisit missing
prerequisites. Bind HTML/source hashes to the session and exercise the actual
interaction. Browser tests stay headless, muted, input-isolated and leave the
system clipboard unchanged.

After a bounded unit, collect an explanation and a fresh application before showing
solutions. Untaught prerequisites need teaching. Assisted work guides the next
explanation and requires a later independent attempt.

## Audit and iterate

Audit every item and dimension. Separate the assessment turn from teaching.
Challenge plausible reasoning errors and changed assumptions. Record raw answers,
source-based assessment, specific gaps and next teaching action. Later failures
reopen earlier passes.

Run a final cross-item audit spanning the original problem, objects, precise
result, whole load-bearing proof chain and boundaries. Require an independent
response and reasoned judgment. Unanswered or unresolved items remain incomplete.
A paper/formal defect returns to preparation and affected re-audits.

For rescue, distinguish a failed mathematical route, a semantic-contract error
and a tool-state failure. Preserve valid results, repair the smallest affected
part, reverify it and return to the original target. Do not disable verification,
change the conclusion, reuse stale hashes or carry old mastery across outcome
drift.

Use `scripts/understanding_session.py` to initialize/check the local record and
derive completion. Read [session records](references/session-records.md).
Never fabricate actor IDs, answers, assessments, substantive reviews or
verification receipts to satisfy a schema. The checker enforces structure and
coverage; the agent must actually judge the mathematical answers.

## Finish

Report outcome readiness, exact understanding coverage, gaps and next step.
Complete only after the full inventory and final audit pass on the bound version.
A pause or generated HTML is intermediate progress. Completion describes this
reader's demonstrated understanding of this version and authorizes no external
publication, upload or cleanup.
