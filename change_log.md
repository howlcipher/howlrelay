# Changelog

## 0.1.1

- Read HowlForge worker checkpoints (`howlforge.checkpoint/v1`, the ecosystem's machine handoff between AI workers) as `worker_checkpoint` evidence. Their remaining work becomes the next action and their changed files the files involved when the continuity documents say nothing. Other `checkpoint.json` files are ignored.

- Howl interop contract: `howlrelay interop --json` prints the `howl.interop/v1` descriptor. HowlDream envelopes are read only when `schema_version` is `howl.exploration_result/v1` (what HowlDream writes); any other shape is skipped and reported instead of read field by field. HowlProof's `howlproof-handoff.md` (`howlproof handoff --for relay`) is used when there is no `HANDOFF.md`. The HowlFrame probe runs the documented `howlframe --version` instead of `-help`. `generator_version` follows the package version. Python 3.11 is required, like the rest of the ecosystem.

- Support the documented `--json` and `--yaml` output shortcuts on status, handoff, and brief. Conflicting format options fail with an actionable usage error.

* Support opt-in published HowlProject roadmap evidence for continuity.
* Document how wheel installations supply the standalone canonical exporter to HowlRelay.
* Verify explicit failure on incompatible canonical export schemas.
* Use current canonical milestone order with optional historical source claims.
* Verify native canonical plan evidence without a historical import.
* Require matching canonical roadmap evidence when a repository declares its project ID.
* Verify marked repositories suppress local roadmap evidence and restore legacy reads on rollback.
* Cover unattended canonical roadmap CLI use with a private-data-free CI fixture.
* Keep the legacy checkout smoke gated on an unmarked repository during canonical cutover.
* Isolate unattended contract tests from caller credentials and cover all CLI refusal paths.
* Pin current checkout and Python setup actions to remove the hosted runner deprecation warning.
* Activate canonical `.howlproject` marker (`howlrelay`), normalize checklist work in `howl-workspace`, enforce canonical CI refusal without `--canonical-roadmap`, and archive/remove local `ROADMAP.md`.
