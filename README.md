# HowlRelay

[![CI](https://github.com/howlcipher/howlrelay/actions/workflows/ci.yml/badge.svg)](https://github.com/howlcipher/howlrelay/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

> **HowlRelay is an async-first coordination and handoff system for distributed engineering teams.**
>
> It makes work state, decisions, blockers, evidence, dependencies, and next actions transferable without requiring constant meetings or employee surveillance.
>
> **Measure the work system, not the worker.**

---

## The Problem

Modern distributed engineering teams suffer from two opposing failure modes:

1. **Synchronous Meeting Saturation:** Because the state of work is fragmented across git branches, uncommitted local changes, ephemeral chat threads, and human memories, teams schedule endless status meetings just to answer: *"Where are we, what's blocked, and who owns what next?"*
2. **Surveillance Creep:** In response to remote work visibility challenges, management tools increasingly monitor keystrokes, active windows, mouse activity, webcam feeds, and presence dots. This confuses *visibility of the worker* with *observability of the work* and destroys trust.

Distributed engineering teams do not need surveillance. They need **explicit, verifiable, and transferable work state**.

---

## Core Thesis & Philosophy

- **Remote and distributed work should be evaluated by whether work is observable, transferable, verifiable, and capable of continuing asynchronously — not by whether workers are physically visible.**
- **Intent is not authority, and opinion is not evidence:** Work claims must be backed by verifiable artifacts (commits, diffs, tests, documented decisions, CI results).
- **Never fabricate missing information:** `Unknown` is strictly preferable to guessed or hallucinated state.
- **Evidence-based meeting recommendations:** A meeting is not deemed "unnecessary" based on LLM whims. Instead, HowlRelay analyzes unresolved architectural decisions, critical blockers, and test evidence to recommend whether synchronous discussion is genuinely required.

---

## Anti-Surveillance Policy

HowlRelay adheres to an explicit privacy policy:
- **Prohibited signals:** Keystroke monitoring, mouse tracking, webcam or microphone captures, desktop screenshots, active window tracking, chat presence tracking (Slack/Teams), idle time tracking, physical office attendance/badge tracking, and raw hours-online metrics.
- **Filtering & Sanitation:** Ingestion adapters reject or sanitize surveillance signals before they can influence work-system assessments.

---

## What HowlRelay Is NOT

* NOT an employee monitoring system.
* NOT a keystroke or mouse tracker.
* NOT a replacement for Jira, Slack, or Microsoft Teams.
* NOT an AI meeting-notes generator.
* NOT activity-theater software.

---

## CLI Interface

HowlRelay provides three primary local-first commands:

```bash
# 1. What is the current state of this project or workstream?
howlrelay status

# 2. What does another engineer or agent need to continue this work without talking to the previous person?
howlrelay handoff

# 3. What does the broader team need to know without scheduling a status meeting?
howlrelay brief
```

### Options & Formats
All commands support structured export and target repository selection.
`--json` and `--yaml` are shortcuts for `--format json` and `--format yaml`.
Specify one format option per command:
```bash
howlrelay handoff --repo /path/to/project --format markdown
howlrelay handoff --json
howlrelay handoff --yaml
howlrelay handoff --update-handoff  # Writes directly to HANDOFF.md
```

---

## Howl Ecosystem Relationships

HowlRelay is built to integrate with the broader **Howl** ecosystem:

* **[HowlFrame](https://github.com/howlcipher/howlframe):** Capability-bounded execution runtime and policy verification engine. HowlRelay integrates with HowlFrame policies when present, while remaining fully functional offline with zero mandatory dependencies.
* **[HowlPlane](https://github.com/howlcipher/howlplane):** AI engineering control plane.
* **[HowlChangeOps](https://github.com/howlcipher/howlchangeops):** Policy-driven release authority and verification boundary.
* **[HowlWriter](https://github.com/howlcipher/howlwriter):** Citation, provenance, and verification system.
* **[HowlDream](https://github.com/howlcipher/howldream):** HowlRelay reads its `exploration_envelope.json` files (`howl.exploration_result/v1`; any other `schema_version` is skipped and reported) as advisory evidence.
* **[HowlForge](https://github.com/howlcipher/howlforge):** a worker's handoff bundle (`checkpoint.json`, `howlforge.checkpoint/v1`, found up to five levels deep) is read as continuity evidence: what the last worker completed, what remains, the last verified commit, and whether it is safe to resume. When the continuity documents name no next action, the checkpoint's first remaining item does.
* **[HowlProof](https://github.com/howlcipher/howlproof):** `howlproof handoff --for relay` writes `howlproof-handoff.md`, which HowlRelay reads as the handoff when the repository has no `HANDOFF.md`.

`howlrelay interop --json` prints the `howl.interop/v1` descriptor from the [Howl interop contract](https://github.com/howlcipher/howl/blob/main/docs/INTEROP.md); exit codes are 0 ok, 1 error, 2 usage error.

---

## Architecture

```text
               +-------------------------------------------+
               |             HowlRelay CLI                 |
               |     (status | handoff | brief)            |
               +---------------------+---------------------+
                                     |
                       +-------------v-------------+
                       |   Handoff Engine / Core   |
                       | - Anti-Surveillance Gate  |
                       | - Meeting Recommendation  |
                       | - Provenance & Envelope   |
                       +-------------+-------------+
                                     |
        +----------------------------+----------------------------+
        |                            |                            |
+-------v--------+          +--------v---------+         +--------v--------+
|   Git Adapter  |          | Continuity Docs  |         |  Test Runner    |
| (branch, diff, |          | (PROJECT_STATE,  |         | (pytest, junit, |
|  log, status)  |          |  HANDOFF, ADRs)  |         |  exit codes)    |
+----------------+          +------------------+         +-----------------+
```

---

## Dogfooding Experiment

HowlRelay is developed using its own principles from day one:
1. Every engineering session appends to `JOURNAL.md`.
2. Every session passes the baton via an authoritative `HANDOFF.md`.
3. HowlRelay generates handoffs for **its own repository**, comparing the output against manual handoff documents to continuously refine accuracy and completeness.

---

## Current Project Maturity

- **Current Status:** Pre-Alpha / Experimental (Milestones 0 & 1).
- **Implemented:** Core local Git, continuity doc, and test evidence adapters; normalized WorkState and HandoffEnvelope domain models; evidence-grounded meeting recommendation engine; CLI commands (`status`, `handoff`, `brief`).
- **Upcoming:** HowlFrame policy binding, GitHub PR/Issue adapters, distributed work health analytics.

---

## Installation & Development

```bash
# Clone the repository
git clone https://github.com/howlcipher/howlrelay.git
cd howlrelay

# Create virtual environment and install
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Run tests
pytest

# Run linter
flake8 src tests
```

---

## License

[MIT](LICENSE) Copyright (c) 2026 HowlCipher

### Checkpoint ingestion security

HowlForge checkpoints are untrusted worker reports, never authorization to execute
or resume work. Relay recommends review before resuming and retains the source
path and SHA-256 of the bytes it inspected. It validates the complete vendored
`howlforge.checkpoint/v1` schema, including nested decisions and verification.
Malformed documents are ignored; required JSON types are never coerced.

Discovery is limited to depth 5, 4,096 entries, and 2 seconds. Collection examines
at most 64 files, each at most 1 MiB, with a 2-second collection deadline and a
2-second read deadline. Directory components and files are opened relative to
pinned directory descriptors without following symlinks; special files are refused.
The elapsed budgets are checked between filesystem operations: they cannot cancel
an operating-system filesystem call stalled by a broken remote mount. Use local
repositories for inspection. Platforms without descriptor-relative no-follow opens
skip checkpoint ingestion rather than fall back to unsafe path reads.

Schemas are copied unchanged from HowlForge commit
`9dbee38a9e85733f7bfd39c8da7f1ab574993d04` (`schemas/{checkpoint,verification,decisions}.schema.json`).
In particular, embedded verification requires its `schema_version`; earlier Relay
fixtures omitted it and have been corrected. Invalid legacy documents must be
regenerated or corrected by their producer.

An operator can select an immutable published HowlProject roadmap for status,
handoff, or brief with `--canonical-roadmap HOWLPROJECT_CLI WORKSPACE COMMIT
PROJECT`. Use the trusted standalone `howlproject.py` module and a private,
trusted local workspace. HowlRelay runs the module with its own Python in
isolated mode. With a wheel installation, use its Python interpreter to
locate the module file:

```sh
path/to/howlproject-venv/bin/python -I -c 'import importlib.util; print(importlib.util.find_spec("howlproject").origin)'
```

Pass the resulting `howlproject.py` path as `HOWLPROJECT_CLI`. The generated
console launcher depends on its environment and is unsuitable for this
script interface. Configured reads fail when the project or pin is unavailable,
stale, or incompatible. The continuity evidence includes digests and
historical status labels. It does not emit the archived text. Unconfigured
repositories still use repository-local continuity documents during rollout.

During a reviewed cutover, place the stable project ID in a regular
`.howlproject` file at the repository root. Once present, the marker requires
a matching canonical roadmap configuration and disables local roadmap
fallback. It carries no CLI path, workspace location, pin, or execution
authority. Keep the original roadmap during verification and confirm
that CI and all active callers can supply matching canonical evidence.

Use ASCII and an optional LF newline for the marker. If a reviewed cutover
must be reversed, restore the original roadmap and remove the marker in a
forward commit before reverting the canonical workspace reference.

The CI regression suite exercises the marker and all three caller commands
with a disposable synthetic export. The fixture checks missing, mismatched
and stale configurations without accessing a private workspace. Production
callers still need the trusted local exporter and published workspace pin.

The checkout-based CI handoff smoke runs while the root marker is absent.
After activation, the same CI suite keeps the synthetic canonical contract
test active. A private deployment canary verifies actual published records
with the operator's configuration before activating the marker.

Hosted CI pins its checkout and Python setup actions to specific upstream
commits and runs the Python 3.11 through 3.13 matrix.
