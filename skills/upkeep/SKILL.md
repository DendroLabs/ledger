---
name: upkeep
description: Keep a non-programming project's continuity records current (story/series bibles, manuscripts, essays, research logs, worldbuilding, KBs). As of 2026-10-09 this is the writing/research profile of the ledger system; the skill now sets the profile up and hands the as-you-go and wrap-up work to updoc. Triggers: "upkeep", "update the bible", "keep continuity current", "save progress"/"wrapping up"/"about to clear" on a writing, research, or other non-code project.
---

# Upkeep

Writing and research projects are ledger projects with the `writing` or `research` profile.
The spine document (STORY-BIBLE.md, OUTLINE.md, RESEARCH-LOG.md, PROJECT-LOG.md) keeps the
narrative parts: READ ME FIRST, progress and next-up, voice and style rules, POV and cast
balance, the files map. The facts that must never drift live in ledgers, one dated line each,
written the moment they are established:

| Profile  | Ledger          | Holds                                              | Binds before            |
|----------|-----------------|----------------------------------------------------|-------------------------|
| writing  | tasks/canon.md  | established facts: names, ages, prices, places     | writing a fact          |
| writing  | tasks/threads.md| PLANTED threads and their PAID-OFF / DROPPED lines | closing or paying off   |
| research | tasks/claims.md | claim -- source: ... -- UNVERIFIED | VERIFIED      | citing a claim          |
| both     | tasks/decisions.md | settled choices with over / why / reopen if    | any choice              |

The CLI is the path on the `CLI:` line of the LEDGER STATUS dashboard already in this conversation
(the SessionStart brief prints it; with no brief in context, `claude plugin list` shows the plugin's `Read from:` folder and the CLI is `bin/ledger` inside it). `ledger` below means that path.

## First time on a project

1. `<plugin root>/ledger-init.sh --profile writing .` (or `research`; `ledger-init.sh` sits in the plugin root, the parent of the CLI's `bin/` folder).
   It writes `ledger.toml` and the profile's heads. Do NOT create `tasks/lessons.md` entries for prose craft; those are decisions
   or canon.
2. Find or create the one spine document; never spawn a duplicate. It opens with READ ME FIRST
   and PROGRESS, links to the ledgers, and uses ASCII tables, `--` for dashes, no emojis.
3. Backfill `canon` and `threads` (or `claims`) from what is already on the page:
   `ledger add canon <character> "ESTABLISHED <fact> -- where: ch3"`.

## As you go (default, lightweight)

After each chapter, section, research batch, or user correction: one `ledger add` per new fact,
thread, claim, or decision, plus a targeted edit to the spine's progress line. Naming
collisions, pronounceability, and loaded names are flagged the moment a name lands, as a
`decisions` PARKED line if unresolved. Skews (POV balance, representation) are noted in the
spine as they form, not at the end.

## Wrap-up

Run the `updoc` skill. Its section 5 covers the spine document, section 2 the ledgers, and
section 9 peels, lints, and gates. For a well-maintained writing project the continuation prompt
can be as short as "Let's keep working on <project>", because the brief already carries
everything; say so rather than duplicating it.
