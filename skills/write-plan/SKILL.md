---
name: write-plan
description: >-
  How to research and write any plan - research steps, required sections and
  writing style. Use whenever writing, drafting, updating or saving a plan, or
  when asked to "write a plan", "plan this out", "lay out how you'd...", "how
  would you approach this", "write a handoff", or for a design doc, test plan,
  rollout, migration or investigation plan (code or non-code). Also use when the
  user wants a written approach before implementation, even without the word
  "plan". Do NOT use for implementing, critiquing, grilling or summarising an
  existing plan, or for general questions about planning.
---

# Write plan

The user reads plans to check understanding and approve decisions before work starts. Plans may also be handed to another agent or a later session, possibly a less capable model, with no access to this conversation. So plans must be well researched, complete, quick to scan, and self-contained.

## Research before writing

Pick the depth first:

- **Light** (one or two files, request already clear): read the code you will change plus its direct callers and tests. Skip the earlier-work step.
- **Full** (several areas, or a change to protocols, config, stored data or output formats): all steps below.
- Either way, stop once further reading would not change the plan. Keep tool output small (only the fields and lines needed) and batch independent lookups.

Steps:

- **Earlier work**: existing branches, PRs/MRs, and overlapping plans.
- **Code**: on the latest default branch, not a personal or stale checkout. Trace the feature end to end (where it is defined, stored, sent, shown in each UI, written to output files, read by tools). Read callers and existing tests. Read files you will edit whole; elsewhere only the relevant functions.
- **Settle assumptions yourself**: read the function, not its name; check tests; if cheap, run a scratch test (scratchpad only, never a shared checkout); check claims in comments against code or data.

## Align before drafting

If the user is unavailable (headless or subagent run), skip this section: record open items in `Assumptions` as `[Unconfirmed]` and choices in `Decisions` as `Proposed by agent (needs sign-off)`.

Otherwise, align at architecture, interface, and trade-off altitude before drafting the full plan (defer file/symbol detail to the plan template). Walk the **design tree** frontier-first: settled answers reshape downstream questions and prune or recompute dependent proposals.

### 1. Bounded grilling (problem and constraints)

- Scope: only gaps code cannot answer - missing or contradictory requirements (`R`), unsettled assumptions (`A`), scope boundaries, and product/hardware constraints. Do not ask what the code answers; keep solution trade-offs out of grilling.
- Cap: up to **3 rounds of 4 questions** (0 rounds if request and code leave no open requirements or assumptions). Ask the highest-impact frontier questions first; each round's answers reshape the next.
- No fold-outs in grilling.

### 2. Proposals (solution trade-offs)

- Scope: every design choice where a reasonable reviewer might choose differently ("how should we do this" - 0 proposals if none exist). Number directly as `D1`, `D2`... so approved proposals map 1:1 into `## Decisions`.
- Batching and order: present independent proposals on the current tree frontier, ordered by plan impact (most foundational first). Hold child proposals that depend on an unapproved parent for the next round.
- Pushback rule: every proposal starts `Pending approval`. If the user pushes back on `Dk`, assume they have not read beyond `Dk` - resolve `Dk`, prune or recompute dependent branches, and re-present unread survivors (`D > Dk`).
- Content per proposal:
  - **Visible**: `Dn - <title>`, concrete choice, `Status: Pending approval`, and `Why` (rationale).
  - **Visual (when warranted)**: include an inline diagram or chart when the proposal changes component boundaries, data/control flow, protocol framing, or state transitions, or compares options quantitatively (trade-off matrix, latency/memory/cost chart, timeline). Omit visuals for scalar/policy choices.
  - **Fold-out (alternatives only)**: use fold-outs ONLY when showing proposals. Place one collapsed `<details>` per proposal (never `open`, and no per-alternative fold-outs) containing the rejected alternatives as plain titled entries like `Why not <Alt A>?` or `<Alt B> instead?`.
- Rendering medium:
  - **Rich HTML / inline widget UIs** (e.g. Antigravity via `generative_ui` `<agent-embed>`, Claude Code desktop inline HTML/artifacts, or equivalent): render proposals as an inline HTML widget placing the visual side-by-side with the proposal and its collapsed `<details>` on wide viewports (stacking cleanly on narrow viewports).
  - **Markdown UIs (IDE preview, GitHub, GFM chat)**: stack visual above GFM `<details>` (include blank lines after `</summary>` and before `</details>` so Markdown inside parses):
    ```markdown
    **D1 - <title>**: <concrete choice> *(Pending approval)*
    - **Why**: <rationale>

    <optional ASCII or Mermaid diagram>

    <details>
    <summary>Alternatives - Why not <Alt A>?; <Alt B> instead?</summary>

    - **Why not <Alt A>?**: <trade-off / rejection reason>
    - **<Alt B> instead?**: <trade-off / rejection reason>

    </details>
    ```
  - **Plain terminal TUIs**: omit `<details>` tags and format alternatives as indented sub-bullets.
- Done when: every proposal on the design tree is approved (or explicitly deferred to `Assumptions`). Then draft the full plan.

## Plan document style

Applies to the written plan document (not interactive proposal widgets). No fold-outs in the plan document; approved proposals become flat `## Decisions` bullets.

- Lists only (bullets, or numbers where the template uses them); fragments are fine. Prose only in the Summary.
- Never refer to the conversation ("as discussed", "the option you liked"). Name every file, symbol and decision concretely.
- State each fact once; elsewhere point to it by ID ("per D2", "see R3"). Do not restate the request; Goals holds the understanding.
- Code: signatures, data structures and pseudocode only; short fragments where words would be less clear.
- Visuals: Mermaid blocks (`flowchart`, `sequenceDiagram`, `stateDiagram-v2`, `xychart-beta`) or ASCII diagrams are allowed in `Current Behaviour` and `Detailed Design` (or their non-code equivalents) when they clarify structure, flow, state, or quantitative data.
- ASCII only. Use `->`, `-`, `"`.
- Section structure: keep every section role and order present, even for small tasks (write `N/A - <one-line reason>` if one does not apply; exception: Handoff). Use the template headings as defaults for code/hardware plans; for non-code plans, adapt headings to fit the domain while preserving the same roles and IDs (e.g., `Current Behaviour` -> `Baseline`, `Detailed Design` -> `Plan Details` / `Curriculum`, `Implementation Steps` -> `Action Steps` / `Milestones`), and collapse `Software Verification` + `Hardware Verification` into a single `Verification` / `Checkpoints` section.

## Template

```markdown
# <Plan title>

- Status: Draft | Approved | In progress | Done
- Repo/branch: <repo path> @ <branch, or N/A>
- Updated: <YYYY-MM-DD>

## Summary
Short paragraph (2-5 sentences) or 2-5 bullets: what changes, why, and the overall approach.

## Goals / Requirements
- R1: <requirement as understood, testable where possible>

## Current Behaviour
- How the system/process works today, relevant parts only; cite `path:line` where useful.

## Assumptions
- A1: <assumption> [Confirmed by user | Unconfirmed] - If wrong: <what changes, by ID>

## Out of Scope
- <item> - <why excluded, if not obvious>

## Decisions
- D1: <choice>
  - Why: <reason>
  - Otherwise: <alternative> - <why not>; <alternative> - <why not>
  - Status: Confirmed by user | Proposed by agent (needs sign-off)

## Detailed Design
- C1: [New|Modify|Delete] `<repo-relative path>`: `<symbol>` - <what changes> (per Dn, only if it applies to the whole file)
  - C1.1: <signature, data structure, pseudocode or behaviour> (per Dn)
  - C1.2: <...>

## Implementation Steps
1. [ ] <one logical change>
   - Changes: <C1, C2.1-C2.4>
   - Done when: <build/check passes; Tn, Tm pass>

## Risks and Edge Cases
- <risk or edge case> - <mitigation or handling>

## Software Verification
- T1 (R1, R2): <name>
  - Setup: <preconditions>
  - Action: <what is done>
  - Expected: <observable result>
- T2 (R3): <self-explanatory case> -> <expected result>
- Equipment / setup: <environments, tools, test data needed>

## Hardware Verification
- T3 (R4): <name>
  - Setup / Action / Expected (as above)
- Equipment / setup: <boards, fixtures, instruments, firmware versions>

## References
- Docs, datasheets, related MRs/PRs, source files read.

## Handoff
- Read first: <files/docs to load before starting, in order>
- Conventions: <coding standard or skill to apply>; mirror <existing code> at `path:line`
- Commands:
  - Working dir: <path>
  - Build: `<cmd>`
  - Test: `<cmd>`
  - Lint / flash / deploy: `<cmd>` or N/A
- Constraints:
  - Do not touch: <files/interfaces>
  - Keep compatible: <APIs, protocols, file formats>
  - No new dependencies without asking.
- Stop and ask when:
  - An [Unconfirmed] assumption proves false.
  - The design needs to change.
  - A test still fails after <N> fix attempts.
  - A change not in Detailed Design is needed.
- Deviations log (implementer appends):
  - Step <n> / C<n.m>: <what differed> - <why>
- Definition of done:
  - All steps checked; all tests pass; build clean.
  - Deliverable exists: <MR/PR opened, file written, etc.>
  - Report back: what was done, deviations, anything not verified.
```

## Section notes

- **IDs**: R, A, D, T and steps as in the template. Detailed Design (or non-code equivalent) items use `C<n>` and sub-items `C<n>.<m>`. Number tests sequentially across Verification section(s). Every requirement needs at least one test/check; if one cannot be verified, say why under it.
- **Header**: keep Status and Updated current on every edit.
- **Goals**: mark requirements you inferred rather than read as `(inferred)`.
- **Assumptions**: only those that, if wrong, would change the design or tests. Do not restate standing rules (global rules, GEMINI.md/AGENTS.md, coding style).
- **Decisions**: a D entry only where a reasonable reviewer might choose differently; state obvious choices inline in Detailed Design. With no real alternative, write `Otherwise: none considered`. Mark "Confirmed by user" only if they confirmed it in this conversation or a referenced source.
- **Detailed Design** (or non-code equivalent): put `(per Dn)` on the sub-item where the decision lands, not as a range on the parent item.
- **Implementation Steps**: order and completion only, each small enough to verify alone. Cite design items under Changes; do not repeat them.
- **Verification**: one-line form when setup and action are obvious; Setup/Action/Expected otherwise, and always for hardware. For non-code plans, describe how success is checked (review, dry run, measurement).
- **Handoff**: include only when another agent, subagent or later session implements the plan, or the user asks; otherwise omit it. If unsure, ask. Commands must be exact and runnable, not "run the tests".

## Drafting vs approved

- **While Status is Draft**:
  - IDs and list numbers may have gaps or be out of order. Renumber everything sequentially in one pass, updating every reference, only when the plan moves to Approved or the user asks.
  - Rewrite changed or overturned decisions in place, with no history.
- **From Approved on**:
  - Do not renumber; new items take the next free number, so references stay valid.
  - Record changes to decisions under the decision: `- Changed <YYYY-MM-DD>: was <old choice> - <why>`.

## Saving

- **Draft**: write to the Antigravity artifact directory (with feedback enabled) for review.
- **Approved / on request**: save to `<agent-sessions-dir>/<ShortName>/plan-<topic>.md` (using the agent sessions directory defined in global rules, e.g. `GEMINI.md` / `AGENTS.md` / `CLAUDE.md`), `<topic>` short kebab-case (e.g. `plan-uart-timeout.md`).
