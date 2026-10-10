---
name: cont
description: Resume a session by reading the ledger brief and prior-session artifacts. Use when the user says "cont", "continue", "pick up where we left off", "resume", or starts a new session on an existing project.
---

# Continue

Resume work from where the last session left off. Read the brief, orient, then execute.
The CLI is the path on the `CLI:` line of the LEDGER STATUS dashboard already in this conversation
(the SessionStart brief prints it; with no brief in context, `claude plugin list` shows the plugin's `Read from:` folder and the CLI is `bin/ledger` inside it). `ledger` below means that path.

## 1. Read the brief

If a `LEDGER STATUS` dashboard is already in this conversation (the SessionStart hook prints
`ledger brief` when the project has a ledger), do not run it again. Otherwise run:

    ledger brief

It prints, in order: the dashboard (first, so it survives the 2 KB preview Claude Code shows
of a large hook output), `continue.txt`, the handoff file it points at (read it in full; it is
the self-contained continuation prompt), `tasks/todo.md`, the ACTIVE block of `tasks/lessons.md`,
every ledger the project declares (decisions, parts, ...), and the `## Hazards` block of
`CLAUDE.md`. That is the whole resume packet. If the hook output was persisted to a file
("Output too large"), read that file in full before orienting.

**Do not bulk-read `history/`** or `tasks/archive/`. Those are append-only detail, opened only
when the handoff, a task, or the user points at a specific file. A head shown as
`[OVER BUDGET: ... truncated]` is a legacy head: say so, offer `ledger migrate --dry-run`, and do
not open the rest of it unless the user asks.

## 2. Orient

Before doing anything:

- **Clock.** The dashboard's `updated ... (N days ago)` line is the elapsed time; use it, not a
  guess, before claiming any "daily" count or spend. `OVERDUE` and `STALE` lines are the
  frozen-clock cure: restate each in one sentence.
- **Stale check.** The handoff's `## Verification` names a branch, a commit, and a test baseline.
  Compare with `git log --oneline -3`, `git status --short`, and `git branch --show-current`.
  If the work it describes is already committed, or the tree does not match, say "handoff is
  stale" and what differs before touching anything.
- **Verify before any paid or irreversible queued action.** If the next step orders, deploys,
  flashes, rents, or runs something that bills, first check that it was not already done: the
  matching ledger line, the output files, the git log. A stale head sends you to pay twice.
- **Decisions bind.** Every `DECIDED` line in the brief constrains this session. To change one,
  `ledger add decisions <kw> "DECIDED ... -- over: ... -- why: ... -- reopen if: ..."` with the
  new choice; never edit the old line.
- **Hazards.** Restate each `## Hazards` line in one sentence and follow its GUARD.
- **Budgets.** An `OVER` head is reported, never edited by cont. Say which head, by how much, and
  offer the options: `ledger peel -n` (what would move), or promote a rule out of the head. The
  user picks; the next updoc does the peel.
- Run the handoff's verification steps. Spot-check any file or line number it names.

## 3. Execute

Follow the remaining work items from the handoff. Apply the same rules as any other task:

- Plan first if non-trivial (3+ steps). Track progress in `tasks/todo.md`.
- The moment a decision, order, lesson, or parked branch happens, record it with `ledger add`
  (it stamps the date, checks the shape, and refuses a duplicate). Not at the end.
- Verify each step before moving on.
- For long multi-milestone work use the `relay-build` skill.

## 4. No continue.txt?

`ledger status` shows which heads exist. If none do, check the project `CLAUDE.md` for a
"Session Start" section. If nothing points to specific work, say there is no continuation state
and ask what to work on; offer `<plugin root>/ledger-init.sh .` for a new project (`ledger-init.sh` sits in the plugin root, the parent of the CLI's `bin/` folder).
