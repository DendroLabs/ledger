---
name: updoc
description: Persist all session context before clearing or compacting. Use when the user says "updoc", "clear context", "compact", "wrapping up", "about to clear", "save progress", or any time context is about to be lost and work-in-progress needs to be captured. Covers code, hardware, writing, and research projects (the ledger profile decides which ledgers exist).
---

# Updoc

The user is about to clear or compact context. This is the last chance to persist anything
useful from this session. A future session, human or model, picking up this project cold should
be able to understand what was done, what was decided, what is in flight, what is left, and how
to continue, without re-discovering anything the hard way.

The CLI is the path on the `CLI:` line of the LEDGER STATUS dashboard already in this conversation
(the SessionStart brief prints it; with no brief in context, `claude plugin list` shows the plugin's `Read from:` folder and the CLI is `bin/ledger` inside it). `ledger` below means that path. It does every
mechanical step (dates, line shapes, duplicates, peeling, budgets). You write the prose.

## The file model

- **Heads** are read in full on every resume and have hard byte budgets: `continue.txt` (2 KB),
  `tasks/todo.md` (8 KB), `tasks/lessons.md` (6 KB, an ACTIVE block of <= 25 one-line rules),
  and every ledger the project's `ledger.toml` declares (`tasks/decisions.md` 8 KB always;
  `tasks/parts.md`, `tasks/rig.md`, `tasks/envs.md`, `tasks/canon.md`, ... by profile).
- **History** is append-only dated detail under `history/<name>/`, read only when a head points
  at it. `docs/` holds tracked why/how narratives.

**Never grow a head.** New detail lands in `history/`; a head only shrinks. `ledger peel` moves
finished lines there verbatim. Over budget is a report, never a block: say which head, show
`ledger peel -n`, and offer the options. The one gate is section 9.

First time in a project: run `<plugin root>/ledger-init.sh .` (`ledger-init.sh` sits in the plugin root, the parent of the CLI's `bin/` folder; adds only what is missing,
gitignores `continue.txt` and `history/`). A project with big legacy heads gets
`ledger migrate --dry-run` and `<plugin root>/MIGRATION.md`, in its own session.

Pick the slug once: `<YYYY-MM-DD>-<short-kebab-task-slug>` with today's real date (`date`).

Work through the sections in order, skipping any that do not apply.

## 1. Lessons

Review the session for problems that took real effort: debugging dead ends, environment
quirks, tooling workarounds, corrections the user made. Write the full entries to
`history/lessons/<slug>.md` (problem, misleading symptoms, root cause and fix, how to avoid).
Then one line each:

    ledger add lessons <keyword> "<the rule in one sentence> -> history/lessons/<slug>.md"

`<keyword>` is the tool, file, or subsystem a future failure message would contain. The CLI
refuses a duplicate and refuses to grow ACTIVE past 25; `ledger peel` (section 9) drops lines
older than 14 days. A rule that must hold **every** run is promoted instead: into the project or
global `CLAUDE.md`, a `SKILL.md`, or a referenced doc. When the target needs the user's
permission, draft the exact line as `PROMOTE? <file>: <line>` in section 8.

## 2. Decisions, parked branches, and the profile ledgers

This is the section the old updoc lacked. For every choice made this session that still
constrains future work:

    ledger add decisions <kw> "DECIDED <the choice> -- over: <rejected> -- why: <one clause> -- reopen if: <condition>"

A branch that stopped before resolving, including one that passed 2x its estimate:

    ledger add decisions <kw> "PARKED <the question> -- est. was <n>, became <m> -- stopped because <why> -- reopen if: <condition>"

Anything ordered, deployed, rented, flashed, or established goes to the profile's ledger with
the same command (`parts`, `rig`, `envs`, `spend`, `canon`, `threads`, `claims`; the shape line
at the top of each file shows the fields). A thing that reached a terminal status (INSTALLED,
RETIRED, PAID-OFF, SUPERSEDED, ...) gets a new line with that status; never edit the old one.
`ledger add` writes the dated, shape-checked line and refuses a duplicate; if it refuses, fix
the line, do not bypass it.

Decisions are the source of truth in the repo. Memory (section 4) keeps only pointers to them.

## 3. Todo

`tasks/todo.md` holds **open work only**: `## Open` with one `###` block per live track (what,
next step, its `history/continue/<slug>.md` pointer; `[ ]` items only) and `## Parked` as
pointers to the PARKED lines in `tasks/decisions.md`.

- A done item is deleted (git keeps it); `ledger peel` moves any `[x]` line to `history/todo/`.
- A closed milestone's checklist moves verbatim to `history/todo/<slug>.md`; only its `[ ]`
  survivors stay, in Open or Parked.
- Inline vs. file: what the next session needs to START an item stays inline, however long.
  Why / what happened / procedures go to a tracked `docs/` file with a pointer.
- Every date absolute. `ledger lint` flags "next week".
- Work tracked only in conversation is written out now.

## 4. Memory

Persist what belongs across projects: user preferences, feedback patterns, external references,
and a pointer to this project's ledger. Check `MEMORY.md` first; keep index lines to one line
each; move any memory that has grown into a document into the project with a one-line pointer;
delete what is superseded. Skip anything already in code, git, `CLAUDE.md`, or the ledgers.

## 5. Project documentation

- **README**: update for any change to setup, usage, architecture, or dependencies.
- **CLAUDE.md**: durable facts only. **Hazards are never pruned, shortened, or reworded.** A new
  production-impact fact is drafted as `HAZARD? <file>: <line>` in section 8, not buried in
  lessons.
- **Writing projects** (profile `writing`): the spine document (STORY-BIBLE.md, OUTLINE.md,
  PROJECT-LOG.md) keeps progress, voice rules, and the files map; established facts go to
  `canon`, planted and paid-off threads to `threads`, via `ledger add`. Do this as-you-go after
  each chapter, not only at wrap-up.
- **Code comments**: a non-obvious fix gets a brief why-comment at the spot.

## 6. Plans

Reconcile any active plan with reality; close it if fully executed.

## 7. Handoff and continue.txt

If work is unfinished, write `history/continue/<slug>.md`. It is a **bridge, not a record**: what
compacting would lose (paths, line numbers, exact commands, error text, the next decision) and
nothing that belongs in a head or `docs/`; a pointer replaces a copy. Close any processes you
started; name any that must keep running and why. Sections, omitting empty ones:

    ## Context            <what and why, 2-3 sentences>
    ## Current State      <done so far, with file paths and line numbers>
    ## Remaining Work     <numbered, concrete>
    ## Key Decisions      <pointer to tasks/decisions.md keywords; do not restate>
    ## Pitfalls to Avoid  <dead ends from THIS session not already in lessons ACTIVE>
    ## Verification       <branch, commit, test baseline ("N tests PASS"), commands + expected output>

Then overwrite `continue.txt` (<= 2 KB, ASCII, per-task, not a log):

    # CONTINUE (pointer) -- updated <YYYY-MM-DD>

    HANDOFF: history/continue/<slug>.md
      ^ read IN FULL -- the continuation prompt. <one line: what it resumes>

    STATUS: <one line: where this stands, INCLUDING what is still owed before the physical end state
    (routed? fabbed? flashed? printed? billing?) -- a committed milestone reads as "done" otherwise>

`HANDOFF:` names only the file(s) the next session needs; other tracks are in `tasks/todo.md`.

## 8. Summary

List each file created or modified. Then the y/n approvals:

- `PROMOTE? <file>: <exact line>`
- `HAZARD? <file>: <exact line>`

After clearing, the user says "cont" (or the SessionStart hook has already printed the brief).

## 9. Peel, lint, gate

Run, in order:

    ledger peel          # moves terminal lines, [x] items, expired lessons to history/, verbatim
    ledger lint          # shape and budget findings
    ledger status        # the dashboard, printed for the user

Fix every lint finding (peel more, correct a line, add the missing field) and run `ledger lint`
again. **Do not print the end marker while lint exits non-zero.** An `OVER` head that cannot be
fixed by peeling is a legacy head: say so, point at `ledger migrate --dry-run`, and still do not
print the marker; the user decides. When lint exits 0, print this exact line last:

    --- END OF UPDOC ---
