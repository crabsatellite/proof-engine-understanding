# Proof Engine Understanding

**You are here · Understanding 3.0**

Explain the result in your own words and apply it to a new example.

[Research 2.0](https://github.com/crabsatellite/proof-engine-research) · [Infrastructure 1.0](https://github.com/crabsatellite/proof-engine-infrastructure) · [Paper Infrastructure](https://github.com/crabsatellite/paper-infrastructure-public) · **Understanding 3.0** · [Showcase 4.0](https://github.com/crabsatellite/proof-engine-showcase)

[Start here](#give-the-assistant-what-you-have) · [First project](https://github.com/crabsatellite/proof-engine-research/blob/main/skills/proof-engine-research/references/first-project.md) · [Resume existing work](https://github.com/crabsatellite/proof-engine-research/blob/main/skills/proof-engine-research/references/entry-points.md)

## How the tools fit together

Start here with a paper. You can ask for a preliminary explanation while the proof is being checked. Once you can explain and apply the verified result independently, use Showcase to teach it to someone else.

```mermaid
flowchart TD
    R["Research 2.0<br/>Investigate a question"]
    R -. "Optional" .-> I["Infrastructure 1.0<br/>Track dependencies"]
    R --> P["Paper Infrastructure<br/>Match paper and proof"]
    I --> P
    P -->|"Human review"| U["Understanding 3.0<br/>Explain and apply it"]
    U -->|"Proof gap"| R
    U -->|"Try again"| U
    U --> S["Showcase 4.0<br/>Teach a new reader"]
    S --> A(["A reader tries the idea"])
    A -->|"Needs clarification"| S
    A -->|"New question"| R
    classDef here fill:#115e59,stroke:#2dd4bf,stroke-width:3px,color:#ffffff
    class U here
```

The numbers mark generations of Proof Engine. For a first project, begin with Research. If you already have a proof, draft or teaching example, start where it fits.

Software version 1.0.2.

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

Use Python 3.11 or newer. In one isolated environment install both this [Understanding checkout](https://github.com/crabsatellite/proof-engine-understanding) and the [Paper Infrastructure checkout](https://github.com/crabsatellite/paper-infrastructure-public) at version 8.0.3 or compatible, or use their supplied wheels together:

```sh
python -m pip install "<paper-infrastructure-checkout-or-wheel>" "<understanding-checkout-or-wheel>"
proof-engine-understanding --version
```

Load the entire [`skills/proof-engine-understanding` folder](skills/proof-engine-understanding). In Codex, copy it to `.agents/skills/` in the target project or to `~/.agents/skills/` for user-wide use, then invoke `$proof-engine-understanding`. Compare any existing installation before replacing it. Other assistants can read [SKILL.md](skills/proof-engine-understanding/SKILL.md) and follow its references directly. Use the same Python environment for the scripts. [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

## Teach and check

Explain each definition or proof step at the point where the reader needs it. Ask a short background question if it changes the route. During teaching, the AI watches how the reader reasons and changes the explanation when it sees a gap. A hard result can be kept while the reader learns a smaller piece or works through it with another person. [Adaptive participation](https://github.com/crabsatellite/proof-engine-research/blob/main/skills/proof-engine-research/references/adaptive-participation.md) During assessment, the reader retells, reasons and solves a new task independently. The AI records the response, checks it against the paper and teaches again where needed.

The user supplies the learning goal and their own answers. The AI handles the inventory, manifests, receipts and session files. Introduce verification or Skill internals when they explain a blocker, change the claim, or the user asks to reproduce them.

For the exact formal gate and teaching workflow, see [the workflow](PROOF_ENGINE_3_WORKFLOW.md) and [session commands](skills/proof-engine-understanding/references/session-records.md). An understanding result concerns one reader and one version. [Showcase](https://github.com/crabsatellite/proof-engine-showcase) addresses how strangers can learn from a self-contained page.
