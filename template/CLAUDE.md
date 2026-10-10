# <project> -- working rules

Orientation on resume, in order: `continue.txt` -> `tasks/todo.md` -> `tasks/lessons.md` (ACTIVE
block only) -> {{HEADS}}. Nothing under `history/` unless a head
points at it. This file is short ON PURPOSE: add a rule here only when it has to hold every run.

## Ledger rules (consistency, not just persistence)

- A fact being written down somewhere is NOT the same as it being honored at the next choice.
  The greps below are how a decision made at session 5 still binds at session 50.
- Before any design choice, new or revisited: `grep -i '<keyword>' tasks/decisions.md`. A
  DECIDED line binds. Disagree -> add a new dated line that supersedes it; never edit the old one.
{{BINDS}}
- On the first failure of any attempt, before the second attempt:
  `grep -ril '<keyword>' tasks/ history/ docs/`. Apply any hit and cite the file.
- Every time-bound claim in a head carries an absolute date (YYYY-MM-DD). Report long jobs and
  orders as start / as-of / ETA, never as a bare duration.
- A branch that passes 2x its original estimate STOPS. Write the PARKED line (estimate, what
  happened, what reopens it) in `tasks/decisions.md` BEFORE choosing to push on or abandon.
- Heads only shrink. New detail lands in `history/`; a done item is deleted from its head.
  Budgets: todo 8 KB, lessons 6 KB, {{BUDGETS}}, continue 2 KB.

## Hazards

Actions that can break something live outside the repo (orders placed, firmware flashed, hardware
moved, DNS, payments). Re-read the matching line before ANY action that touches the system.

- <system> -- <what breaks> -- GUARD: confirm-first | pre-approved <YYYY-MM-DD> | never
