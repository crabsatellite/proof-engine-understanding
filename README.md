# Proof Engine Understanding

Proof Engine Understanding is the independent software component for the Proof
Engine 3.0 outcome and reader-understanding workflow. Version 1.0.0 preserves the
reviewed schema-version-1 outcome manifests, reader sessions and completion
receipts formerly shipped inside Paper Infrastructure.

The package prepares and checks evidence for a complete, linearly readable paper,
adaptive HTML teaching, item-by-item teach-back, and a final cross-item audit. It
does not grade mathematical meaning by itself. Human or agent reviewers still
make the substantive correspondence, readability, coverage, authorship and
reader-assessment judgments recorded by the schemas.

## Component boundary

Paper Infrastructure remains an independent dependency. Understanding imports
its shared errors, canonical JSON and path helpers, authorship inspection, profile
loader and signed verification-receipt verifier. Paper Infrastructure does not
need Understanding for its normal paper workflows.

Install the reviewed Paper Infrastructure component first, then Understanding:

```text
python -m pip install <paper-infrastructure-checkout-or-wheel>
python -m pip install <proof-engine-understanding-checkout-or-wheel>
```

The two local paths or wheels may also be passed to one `pip install` command.
Paper Infrastructure 8.0.3 is the minimum compatible component and may need to
be supplied locally until it is available from the selected package index.

If the Paper component is absent, Understanding exits with an installation error.
It never treats a missing dependency or verification receipt as a pass.

## Commands

```text
proof-engine-understanding --version
proof-engine-understanding profile status
proof-engine-understanding profile instructions --topic writing
proof-engine-understanding session init --project <project> --outcome <manifest> --session <path> --reader <opaque-id>
proof-engine-understanding session check --project <project> --session <path>
proof-engine-understanding session complete --project <project> --session <path> --key <existing-key>
proof-engine-understanding session verify-completion --project <project> --session <path> --key <existing-key>
```

For compatibility, the four session commands may be used without the `session`
word. Completion verifies an existing signed Paper Infrastructure receipt in
verification-only mode. It never creates a key or starts a proof command.

## Skill runtime selection

The skill wrappers work with installed packages. For source checkouts, they
accept `--runtime <understanding-src>` and `--paper-runtime <paper-src>`.
`PROOF_ENGINE_UNDERSTANDING_RUNTIME` and `PAPER_INFRASTRUCTURE_RUNTIME` provide
the same explicit selections.

An optional local selector may be stored at
`~/.config/proof-engine/understanding.private.json`, or selected with
`PROOF_ENGINE_UNDERSTANDING_CONFIG`:

```json
{
  "schema_version": 1,
  "runtime": {
    "path": "<proof-engine-understanding-checkout>/src"
  }
}
```

This file selects only the Understanding runtime. Writing and review preferences,
including their instruction paths and the Paper runtime pointer, remain in Paper
Infrastructure's existing profile and are loaded by that component. Public files
contain no personal profile or machine path.

## Development

For an installed development environment, install both local components and the
Understanding development dependencies:

```text
python -m pip install <paper-infrastructure-checkout-or-wheel> ".[dev]"
python -m pytest
```

To test both source trees without installing either package, select their `src`
directories explicitly. In PowerShell:

```powershell
$env:PYTHONPATH="<proof-engine-understanding-checkout>\src;<paper-infrastructure-checkout>\src"
$env:PAPER_INFRASTRUCTURE_CONFIG=""
$env:PROOF_ENGINE_UNDERSTANDING_CONFIG=""
Remove-Item Env:PAPER_INFRASTRUCTURE_RUNTIME -ErrorAction SilentlyContinue
Remove-Item Env:PROOF_ENGINE_UNDERSTANDING_RUNTIME -ErrorAction SilentlyContinue
python -m pytest
```

Build the wheel, source distribution and curated source archive with:

```text
python scripts/build.py
```

The build stages only the curated public source set. It excludes private/profile,
session, key and credential directories; private, environment, key, PEM and
credential filenames; bytecode; caches; and source snapshots. It rejects embedded
absolute Windows paths. Build subprocesses disable default private-profile
discovery.

The software is MIT licensed. Proof Engine method citations and truthful
human-responsibility disclosures belong in each paper according to the actual
framework components and participation recorded for that project.

