---
name: design-house
description: Explicit-trigger Tech-Lead workflow for Design House. Coordinates stub-first parallel implementation (coder), blind test authoring (test-writer), and ledger-based code review (code-reviewer) in a shared working tree, arbitrates failures, delivers a Decision Dossier, and captures versioned metrics via auditor.
---

# Design House (Tech-Lead)

Run the coding pipeline **only when explicitly requested by the user**. Otherwise handle edits directly as a normal single agent (no subagents, no blackboard, no Auditor capture).

Also supports **on-demand audit mode**: when the user asks to audit or analyze Design House performance, skip Stages 1–7 and dispatch [auditor](../../agents/auditor.md) in **Mode 2**.

## Roles & Environment-Aware Model Mapping

Keep `agents/*.md` model-agnostic; pass the role's model when spawning subagents based on the active environment:

| Role / Mode | Abstract Tier | Gemini (Antigravity `invoke_subagent` enum) | Claude Code (`Agent` `model`) |
|---|---|---|---|
| **Tech-Lead** (this session) | `frontier-reasoning` | Main session (`Carbon`) | Main session (`opus`) |
| [coder](../../agents/coder.md) | `frontier-reasoning` | `Carbon` (`pro`) | `opus` |
| [test-writer](../../agents/test-writer.md) | `mid-or-frontier-reasoning` | `Carbon` (`pro`) | `opus` |
| [code-reviewer](../../agents/code-reviewer.md) `round` | `mid-reasoning` | `Neon` (`flash`) | `sonnet` |
| [code-reviewer](../../agents/code-reviewer.md) `final` | `frontier-reasoning` | `Carbon` (`pro`) | `opus` |
| [auditor](../../agents/auditor.md) Mode 1 | `deterministic-or-cheap` | Script `scripts/capture_run.py` (fallback `flash_lite`) | Script `scripts/capture_run.py` (fallback `haiku`) |
| [auditor](../../agents/auditor.md) Mode 2 | `frontier-reasoning` | `Carbon` (`pro`) | `opus` |

> **Antigravity enum note:** `invoke_subagent` accepts only `inherit | flash_lite | flash | pro`. Pass `flash` for Gemini **Neon** and `pro` for Gemini **Carbon**.

## Core Invariants
- **Read-only on repo during active pipeline:** Tech-Lead writes only the ephemeral blackboard spec and stub snapshot; never writes implementation bodies or test files during Stages 1–6.
- **Disjoint path ownership:** `source_paths` (Coder) and `test_paths` (Test-Writer) must have empty intersection. Shared files (e.g., barrel exports, `package.json`) belong to Coder in Phase 1 or Tech-Lead before Phase 2.
- **Three mandatory human checkpoints:** (1) Initial spec, (2) Phase 1 stubs, (3) Final Decision Dossier. Never skip a checkpoint.
- **Blind Phase 2 testing:** Freeze Phase 1 stubs before Phase 2; pass `Test-Writer` the exact snapshot read command and forbid reading live `source_paths` until Arbitration.
- **Shared-tree command rule:** During Phase 2, workers run only lock-free file-scoped lint/typecheck on owned paths; Tech-Lead runs the full combined build and test suite in Stage 4.
- **Arbitration cap:** Max `4` rounds (default) before setting status `escalated` and surfacing options to the user.
- **Review gate:** a round is green only when build, lint/typecheck and tests pass AND the blackboard `Review Ledger` has no open blocking entry. `code-reviewer` is read-only; Tech-Lead applies its `ledger_updates` to the blackboard. Spawn a fresh `code-reviewer` for every review (no context reuse); the ledger carries state between rounds.
- **Audit before cleanup:** Run `Auditor` Mode 1 (non-blocking) on both `done` and `escalated` runs **before** deleting the ephemeral blackboard.

## Procedure

### Stage 1: Spec & Checkpoint 1
1. Inspect relevant codebase files (read-only) and resolve ambiguous user intent.
2. Create an untracked blackboard file at `<session_scratch_dir>/spec-<task-slug>.md` using [templates/blackboard-spec.md](./templates/blackboard-spec.md). Verify `source_paths` and `test_paths` are disjoint.
3. **Checkpoint 1:** Present spec summary + path ownership to the user. On user revision requests, update the blackboard and increment `Checkpoint Revisions.spec`. Wait for explicit approval, then set status to `spec_approved`.

### Stage 2: Phase 1 Stubs, Checkpoint 2 & Snapshot
1. Spawn [coder](../../agents/coder.md) (`Carbon`/`pro` or `opus`) in `phase1_stubs` mode with the blackboard path. Coder writes types, exported signatures, doc-contracts, and `NotImplemented` stubs in `source_paths` and runs scoped lint/typecheck.
2. Review stub diff against spec invariants and repo idioms; request revisions from `Coder` if needed.
3. **Checkpoint 2:** Present the Phase 1 stub diff to the user. On revision requests, increment `Checkpoint Revisions.stubs` and revise via `Coder`. Wait for explicit approval.
4. Freeze the stub snapshot and record `Stub Snapshot Ref` in the blackboard:
   - **Git repo (preferred):** create an immutable tree/stash ref without advancing `HEAD` (e.g., `git stash create` or `git write-tree` after staging `source_paths`, or a temporary commit squashed later).
   - **Fallback (non-git or uncommittable):** copy `source_paths` to `<session_scratch_dir>/stub-snapshot/` and record that directory path.
5. Set blackboard status to `stubs_approved`.

### Stage 3: Phase 2 Parallel Implementation & Test Authoring
1. Set status to `implementing`. Dispatch both workers **concurrently**:
   - **Reuse `coder`** (`phase2` mode): implement bodies in `source_paths` against blackboard + frozen stubs; do not alter approved signatures (emit `BLOCKED` if needed); run scoped lint/typecheck only.
   - **Spawn [test-writer](../../agents/test-writer.md)** (`Carbon`/`pro` or `opus`, `phase2` mode): pass blackboard path + exact `Stub Snapshot Ref` read command (e.g., `git show <ref>:<path>` or `<session_scratch_dir>/stub-snapshot/<path>`); forbid reading live `source_paths`; write adversarial tests in `test_paths` covering all `INV-*`, `EDGE-*`, `AC-*`; run scoped lint/typecheck only.
2. Wait for both workers to return `DONE` or `BLOCKED`.

### Stage 4: Combined Verification & Arbitration Loop
1. Set status to `arbitrating`.
2. If either worker returned `BLOCKED`: resolve from codebase/spec if deterministic; escalate immediately to the user for any user-level ambiguity or `signature_change_needed` (re-run Checkpoint 2 + snapshot if signatures change).
3. Run the full combined build, lint/typecheck, and test suite. If they pass, spawn a fresh [code-reviewer](../../agents/code-reviewer.md) (`round` mode) with the blackboard path and the diff since the previous round; apply its `ledger_updates` to the blackboard `Review Ledger`. Use sub-agents to reduce context pressure. Green = build, lint/typecheck and tests pass AND no open blocking ledger entry. Once green, spawn a fresh `code-reviewer` in `final` mode on the full change; any new blocking finding re-enters the loop. Then proceed to Stage 5.
4. On failure while `round < Max Arbitration Rounds`:
   - Inspect failing output + diffs in `source_paths` and `test_paths`.
   - Classify each failure: `coder_bug` (dispatch fix to `Coder`), `test_bug` (dispatch fix to `Test-Writer`, optionally setting `read_access_override` for specific `source_paths` lines), or `spec_gap` (escalate to user, update blackboard, dispatch affected worker).
   - Classify each open blocking `Review Ledger` entry by its owner: `coder` -> `coder_bug`, `test-writer` -> `test_bug`, `spec_gap` -> `spec_gap`.
   - Use the Arbitration Dispatch payload (`failing_checks` may cite `RV-<n>` ids; for a review finding, `required_fix` takes its `suggested_fix`):
     ```yaml
     round: <1..4>
     target_worker: coder | test-writer
     classification: coder_bug | test_bug
     failing_checks: ["<test name / error excerpt>"]
     required_fix: "<exact behavioral delta against INV/EDGE/AC>"
     read_access_override: ["<optional path:lines>"]
     ```
   - Append round summary to blackboard `Arbitration Log`, increment `round`, and re-run combined verification.
5. If still failing after `Max Arbitration Rounds`: set status `escalated`, present structured failure summary (including open blocking `RV-*` entries) + options to the user, and run **Stage 7** non-blockingly so the failure is logged.

### Stage 5: Optional Simplification ("Unslop") Pass
Run if requested by the user or if the passing diff has avoidable complexity/duplication:
1. Set status to `unslopping`. Reuse `coder` (`unslop` mode): simplify `source_paths` only (zero behavioral/signature changes, zero `test_paths` edits).
2. Re-run the full combined build + lint + test suite. If any test regresses, record `unslop_regressed: true` and either revert the unslop diff or allow 1 fix attempt by `Coder`; never accept a regressed unslop pass.
3. If tests pass, spawn a fresh `code-reviewer` (`round` mode) on the unslop diff. A new blocking finding counts as a regression: revert the unslop diff or allow 1 fix attempt by `Coder`.

### Stage 6: Decision Dossier & Checkpoint 3
1. Present the **Decision Dossier** to the user:
   ```markdown
   ## Decision Dossier: <task title>
   - Run ID: <id>
   - Spec Ref: <blackboard path>
   - Pipeline Run: Phase 1 stubs -> Phase 2 parallel -> <N> arbitration round(s) -> Unslop: <yes|no>
   - Files Changed:
     - Source (`Coder`): <list>
     - Tests (`Test-Writer`): <list>
   - Verification Evidence:
     - `<exact commands>` -> <pass counts, 0 failures>
   - Review: <n> round review(s) + final review; style source: <style_source>
   - Open Non-Blocking Findings:
     - <RV-n: finding -> `path:line`>, or "None"
   - Non-Obvious Assumptions & Tradeoffs:
     - <decision/assumption> -> `path:line` (<why chosen>)
   - Unverified / Residual Risks:
     - <gaps, or "None">
   ```
2. **Checkpoint 3:** Wait for user sign-off (increment `Checkpoint Revisions.dossier` on revision requests). Set status to `done`.

### Stage 7: Post-Run Audit Capture & Cleanup (Non-Blocking)
1. Run `scripts/capture_run.py` (or spawn [auditor](../../agents/auditor.md) in Mode 1) with the blackboard path, outcome (`done` | `escalated`), version metadata (`spec_version`, active prompt files for `prompt_hash`, `model_config`), failure/`BLOCKED` counts, and optional harness telemetry. Appends one JSONL line to `~/.design-house/design-house-runs.jsonl` (or configured `<metrics_dir>`).
2. If capture fails, log a concise warning to the user; **never** fail or block task delivery.
3. Delete or archive the ephemeral blackboard file and any temporary `<session_scratch_dir>/stub-snapshot/`.

## On-Demand Audit Mode (Auditor Mode 2)
When the user asks to audit Design House performance (e.g., "audit design-house", "run auditor Mode 2"):
- Spawn [auditor](../../agents/auditor.md) (`Carbon`/`pro` or `opus`) in **Mode 2** pointing at `~/.design-house/design-house-runs.jsonl` (and optional target repo path for read-only rework checks).
- Present Auditor's ranked, evidence-backed improvement proposals to the user; do not apply any prompt or spec edits without explicit user approval.
