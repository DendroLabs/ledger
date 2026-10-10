# Decisions

The decision ledger. One line per decision, dated, with what it was chosen OVER and what would
reopen it. A DECIDED line BINDS: before making or re-making any design choice, grep this file for
its keyword. To change a decision, add a NEW dated line that supersedes the old one; never edit or
delete the old line in place (the history is the point). Budget 8 KB: a decision whose subject is
finished or fully superseded moves verbatim to history/decisions/<slug>.md.

> Shape: `- YYYY-MM-DD [keyword] DECIDED: <the choice, one sentence> -- over: <alternatives rejected> -- why: <one clause> -- reopen if: <condition> -> history/decisions/<slug>.md`

## Active (still constrains current work)

## Parked (a branch that stopped before resolving)

> Shape: `- YYYY-MM-DD [keyword] PARKED: <the question> -- est. was <n>, became <m> -- stopped because <why> -- reopen if: <condition> -> <pointer>`
> Write the PARKED line BEFORE deciding whether to push on. Re-estimating after the fact is how a
> two-day branch becomes a two-month one.
