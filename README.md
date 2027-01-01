# Proof Engine Understanding

**You are here · Understanding 3.0**

Explain the result in your own words and apply it to a new example.

[Research 2.0](https://github.com/crabsatellite/proof-engine-research) · [Infrastructure 1.0](https://github.com/crabsatellite/proof-engine-infrastructure) · **Understanding 3.0** · [Showcase 4.0](https://github.com/crabsatellite/proof-engine-showcase)

[Start here](#give-the-assistant-what-you-have) · [First project](https://github.com/crabsatellite/proof-engine-research/blob/main/skills/proof-engine-research/references/first-project.md) · [Resume existing work](https://github.com/crabsatellite/proof-engine-research/blob/main/skills/proof-engine-research/references/entry-points.md)

## How the tools fit together

Bring a paper or draft directly to Understanding. A first explanation can start while the proof is being checked. If a proof gap emerges, return to Research. Once you can explain the result and apply it independently, you can teach it through Showcase.

```mermaid
flowchart TD
    T(["I have a topic"]) --> R["Research 2.0<br/>Propose a new question"]
    Q(["I have a question"]) --> W["Work on the question"]
    O(["I want an open problem"]) --> R2["Research 2.0<br/>Search public problems"]
    R --> W
    R2 --> W
    W --> D["Research 2.0<br/>Develop a solution"]
    W --> I["Infrastructure 1.0<br/>Check a claim or proof"]
    D -. "Optional" .-> I
    D --> E["Result and evidence"]
    E --> P["Review the manuscript and challenge its claims"]
    P -->|"Repair a gap"| D
    P -->|"Complete written argument"| V["Reviewed preprint"]
    P -->|"Verify exact statements"| K["Matching Lean proof and receipt"]
    I --> E
    B(["I already have a result"]) --> E
    K -->|"Verified draft and proof"| U["Understanding 3.0<br/>Explain and apply it"]
    E -->|"Result with a source"| S["Showcase 4.0<br/>Teach a new reader"]
    U -->|"Proof gap"| D
    U -->|"Try again"| U
    U --> S
    S --> A(["A reader tries the idea"])
    A -->|"Revise"| S
    A -->|"New question"| W
    A -->|"New topic"| R
    classDef here fill:#115e59,stroke:#2dd4bf,stroke-width:3px,color:#ffffff
    class U here
```

Research can propose questions, find public problems or develop solutions. The highlighted box shows where this repository fits.

Software version 1.1.0.

## What needs a human judgment?

A reviewed preprint can be enough for an initial explanation. For a formal session, compare the exact manuscript with the verified proof first. Then ask the learner to make a decision independently.

[Try the two-observation example](https://crabresearch.com/research/proof-engine-quality?lang=en). If the sum is 3/2 and the sum of squares is 9/4, can you conclude that all four numbers are on the unit circle? Explain which additional input could settle it. The [worked cases](https://github.com/crabsatellite/proof-engine-research/blob/v1.2.0/skills/proof-engine-research/references/manuscript-review.md) are a preliminary reading exercise. Running them cannot complete a learning session.

## Give the assistant what you have

“Help me understand this paper. I know basic probability and can read a short proof.” A PDF, editable draft, link, or project is enough for the assistant to **begin preparation**. Tell it your goal and starting level. The assistant reads the source, prepares the artifacts and reviews, and builds the learning plan.

### Entry to formal Understanding 3.0

The assistant opens a formal session once all of these are ready for the same version and scope:

- **A readable paper or draft** that states the objects, assumptions and exact result.
- **A Lean Kernel-Only proof** of those claims, including their mathematical dependencies, with a current signed verification receipt and only the declared foundational axioms.
- **Paper-to-Lean correspondence and readiness reviews** that bind the proof to the intended mathematics and the learning inventory.

If something is missing, name the first missing result or evidence and prepare it before opening a session. A PDF-only request can receive a first preliminary explanation as soon as the assistant reads the source. Formalization can continue separately with its verification status visible. A draft is fine. The formal gate concerns mathematical correctness and correspondence. Install the current source or the matching wheel so the runtime enforces it.

For a first-project handoff, a real person checks every in-scope paper endpoint
against the exact Lean declarations before formal entry. The assistant prepares
the side-by-side material and records the person's judgments. Use the
[human endpoint review contract](skills/proof-engine-understanding/references/outcome.md#first-project-human-endpoint-review)
and `session init --require-human-endpoint-review`. This records the person's
correspondence check. Demonstrated understanding is assessed during the session.

## Setup for the assistant

Clone [this repository](https://github.com/crabsatellite/proof-engine-understanding) or download its source. From the repository root, create a project environment with `python -m venv .venv` and use its Python and CLI executables.

Use Python 3.11 or newer. From this checkout, run the following in the project environment.

~~~sh
python -m pip install .
proof-engine-understanding --version
proof-engine-understanding init --help
~~~

The session checker is self-contained. Formal sessions also need Git, the
[reviewed outcome and signed kernel receipt](skills/proof-engine-understanding/references/outcome.md)
from your trusted proof runner, and its verification key. Pass a trusted key
path with `--key` or `PROOF_ENGINE_VERIFICATION_KEY`. Keep the key outside the
project. The checker verifies existing evidence and never starts a proof job.

Load the entire [`skills/proof-engine-understanding` folder](skills/proof-engine-understanding). In Codex, copy it to `.agents/skills/` in the target project or to `~/.agents/skills/` for user-wide use, then invoke `$proof-engine-understanding`. Compare any existing installation before replacing it. Other assistants can read [SKILL.md](skills/proof-engine-understanding/SKILL.md) and follow its references directly. Use the same Python environment for the scripts. [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

## Teach and check

Explain each definition or proof step at the point where the reader needs it. Ask a short background question if it changes the route. During teaching, the AI watches how the reader reasons and changes the explanation when it sees a gap. A hard result can be kept while the reader learns a smaller piece or works through it with another person. [Adaptive participation](https://github.com/crabsatellite/proof-engine-research/blob/main/skills/proof-engine-research/references/adaptive-participation.md) During assessment, the reader retells, reasons and solves a new task independently. The AI records the response, checks it against the paper and teaches again where needed.

The user supplies the learning goal and their own answers. The AI handles the inventory, manifests, receipts and session files. Introduce verification or Skill internals when they explain a blocker, change the claim, or the user asks to reproduce them.

For the exact formal gate and teaching workflow, see [the workflow](PROOF_ENGINE_3_WORKFLOW.md) and [session commands](skills/proof-engine-understanding/references/session-records.md). An understanding result concerns one reader and one version. [Showcase](https://github.com/crabsatellite/proof-engine-showcase) addresses how strangers can learn from a self-contained page.

## Research and citation

When describing a learning session, identify the result, its evidence and the task the reader completed. Distinguish an explanation with help from an independent application to a new example.

[The Proof Engine Programme](https://doi.org/10.2139/ssrn.7433118) describes the research goals. [Explore all four tools](https://crabresearch.com/research/proof-engine) to choose a starting point.

For this software, cite [Proof Engine Understanding v1.1.0](https://github.com/crabsatellite/proof-engine-understanding/releases/tag/v1.1.0). The number 3.0 identifies this activity within Proof Engine. The tag identifies the source code.
