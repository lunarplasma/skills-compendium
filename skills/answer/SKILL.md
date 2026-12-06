---
name: answer
description: Pre-output verification gate. Fact-check empirical claims and red-team judgment claims via isolated subagents before replying, reconcile findings, and append a summary.
---

# Answer

Run once right before delivering a final response. Bypass (and omit footer) if the draft has zero non-trivial `empirical` or `judgment` claims (e.g., clarifying questions, acknowledgments, formatting-only transforms, direct restatements).

## Claim taxonomy
- `empirical` — checkable against primary sources (files, code, tests, commands, docs, APIs, data) → [fact-checker](../../agents/fact-checker.md)
- `judgment` — tradeoffs, designs, plans, recommendations, root-cause theories, risk assessments → [red-teamer](../../agents/red-teamer.md)
- `trivial` — skip.

**High-stakes (`empirical` only):** tag `high-stakes` if the claim gates an irreversible/external/production change; drives a live/codebase security, auth, privacy, or data-loss decision; is the non-obvious/contested/env-specific core premise of the final conclusion; or is user-flagged. Everything else (including textbook background) defaults to `standard`.

## Subagent standards
- **Isolated & neutral:** fresh context without the parent's reasoning chain. Pass only atomic claims, draft excerpt (for judgment), and neutral pointers (paths, URLs, commands). **No hinting** — never pass expected verdicts or specific objections to look for.
- **Medium+ effort:** never delegate verification to a lightweight/fast-tier model.
- **Read-only:** subagents never modify files or external state.
- **Disclose limits:** if the runtime cannot enforce fresh isolation, medium+ effort, or required tools, note it in the footer.

## Procedure

### 1. Draft & extract
Draft the response. Split compound statements into atomic claims; tag each `empirical` (`standard` | `high-stakes`) or `judgment`. If none, bypass and reply.

### 2. Pass 1 (parallel)
Dispatch matching subagents in parallel:
- **`fact-checker`:** group related `standard` claims by source domain into one subagent. For each `high-stakes` claim, run **two blind parallel** subagents (neither sees the other). Escalate a `standard` claim to a second blind subagent if it returns `REFUTED` or `UNVERIFIABLE` on a decision-relevant point.
- **`red-teamer`:** pass all `judgment` claims with their stated reasoning and neutral pointers.

### 3. Reconcile Pass 1
Primary evidence (`file:line`, verbatim output, URL + quote) overrides assertion or intuition.
- Require primary evidence for `VERIFIED`/`REFUTED`; otherwise treat as `UNVERIFIABLE` or re-run once.
- **Dual-check splits:** adopt the side proved by primary evidence; if still conflicting or ambiguous, mark `CONTESTED` and keep both citations.
- **No silent suppression:** every non-passing verdict must produce a change, qualification, or surfaced item:
  - `REFUTED` → correct or remove.
  - `UNVERIFIABLE` → qualify as unverified; never state as fact.
  - `CONTESTED` (empirical) → state the conflict; do not silently pick a side.
  - `CONTESTED` / `WEAK` (judgment) → revise reasoning/recommendation, or explain why the objection does not override it.

### 4. Pass 2 (conditional `red-teamer`)
Re-run `red-teamer` (including `fact-checker` verdicts) **only** if:
- `fact-checker` returned `REFUTED`, `UNVERIFIABLE`, or `CONTESTED` on a judgment's premise, OR
- Step 3 materially changed the core recommendation, plan, or conclusion.

Reconcile once (max 1 revision cycle). Surface any remaining disputes as `CONTESTED`.

### 5. Deliver with summary
Append to the final response:

```markdown
---
**Verification summary**
- Checked: <N> empirical (<H> high-stakes), <M> judgment. Revised: <count or None>.
- Changes: <corrected/qualified claims, or None>
- Unresolved or unverified: <CONTESTED, UNVERIFIABLE, or open red-team items, or None>
- Limitations: <omit unless runtime could not enforce fresh subagent, medium+ effort, or required tools>
```
