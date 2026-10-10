# Migrating an existing project to Ledger

For a project that already has history: a `tasks/todo.md` full of ticked items, a lessons file
nobody reads, decisions scattered across memory files, design docs and chat. A fresh project just
runs `ledger-init.sh` and starts; an existing one runs the plan, then the apply, then the five
steps below, in order. Budget a full session for it; the decision backfill is the slow part.

Prompt for the migration session, started in the project's own directory:

```
Apply <plugin root>/MIGRATION.md to this project. Report the dry run before writing anything.
```

## Step 0: pick the profile, plan, apply

```
ledger migrate --dry-run .                      the plan; writes nothing
ledger migrate --apply --profile software .     init + the step 1 peel, mechanically
```

`ledger` is the CLI on the dashboard's `CLI:` line. The profile decides which ledgers exist
besides decisions: `core` none, `hardware` parts + rig, `software` envs + spend, `writing` canon +
threads, `research` claims. An existing `ledger.toml` wins over `--profile`.

The apply first runs the init (`ledger-init.sh` is the same thing): it writes `ledger.toml`, the
heads the profile declares, their `history/` folders, and reports what it kept. On an existing
`CLAUDE.md` it appends a `## Ledger rules` block rendered for the profile (one grep line per
ledger, the right budgets) and, if absent, a `## Hazards` block; both are plain appends you can
move or trim. It never overwrites `continue.txt`, `tasks/todo.md` or `tasks/lessons.md`.

The dry run also lists every head over 4x its budget: those get the legacy peel in step 1, not
hand curation. A head merely over budget is `ledger peel` work later.

## Step 1: peel the legacy heads

Copy the WHOLE old file verbatim to `history/<ledger>/<YYYY-MM-DD>-legacy-migration.md`, then
rebuild the head from its open items. Do not select sections, rewrite, summarise or hand-curate
old content: curation is where false history gets in, and the whole file is a superset in one
command. `ledger migrate --apply` does the copy and resets each legacy head to its template: a
head over 4x its budget, a lessons file with no `## ACTIVE` block, a `continue.txt` with no
`HANDOFF:` pointer. Then, by hand, from the copies:

- `tasks/todo.md`: rebuild `## Open` from the surviving `[ ]` items, each under a `###` track
  header with its handoff pointer. `## Parked` only links to `tasks/decisions.md`.
- `tasks/lessons.md`: fill `## ACTIVE` with at most 25 one-line entries,
  `- YYYY-MM-DD [keyword] <rule> -> history/...`, holding only lessons that still change what the
  next session does. Anything already encoded in `CLAUDE.md` or a skill stays in the copy.
- `continue.txt`: the apply points `HANDOFF:` at the copy, which is now the continuation prompt;
  write the 2-4 line STATUS.

`tasks/` is git-tracked, so `git log -p` keeps every peeled line even though `history/` is
gitignored. Say that in the commit message.

## Step 2: backfill the decisions ledger

This is the step that pays for everything else. A decision is a choice between alternatives that
still constrains future work. It is not a fact (those go in docs or memory), not a process rule
(those go in `CLAUDE.md`), and not a lesson (those are what went wrong and why).

Mine these sources, in this order, and write one `DECIDED` line per decision in
`tasks/decisions.md` with the date it was made as best you can tell:

1. The project `CLAUDE.md`: any "settled", "decided", "rule", "verified", "never" line.
2. Claude memory files for the project (type `project`) and the memory index.
3. `design/` and `docs/`: each doc's stated choices and its "not doing" list.
4. Pre-registration or contract files: the bars, the stopping rules, and any written adjudication.
5. The old lessons file: entries that are really decisions ("we use X not Y") rather than lessons.
6. The todo close-out banners and `git log --oneline` for merges and "closed" or "parked" commits.

For each, the line needs: what was chosen, what it was chosen over, why in one clause, and what
would reopen it. If the "over" or "reopen if" is unknown, write `unknown` rather than inventing
one. A branch that was stopped short of a decision gets a `PARKED` line with the original
estimate if it is on record.

Memory versus ledger, settled once: the ledger is the source of truth for decisions because it is
in the repo and tool-agnostic. Claude memory keeps user preferences, feedback and pointers.
Existing memory files that encode a project decision are not deleted; their index line gets a
pointer to the ledger. New decisions are written to the ledger first and to memory only as a
pointer.

## Step 3: the profile's other ledgers

Each head the profile declares besides decisions holds only what is in flight now, one line per
item in the shape its header shows; `ledger add <ledger> <keyword> "STATUS ..."` checks the
shape. Backfill from the old heads, the old `CLAUDE.md` and the peeled continue file:

- `hardware`: `parts` is every ORDERED, SHIPPED or ARRIVED line (BOM and on-hand inventory go to
  a tracked `docs/` file); `rig` is what is CURRENT on each board (firmware, wiring, config).
- `software`: `envs` is every LIVE or STAGED server or service (host, port, version, launch env,
  how to verify); `spend` is every RUNNING or BILLING pod, paid API run against a ceiling, or
  subscription (spent so far, ceiling, as-of, terminate-by). A trained checkpoint on disk or a
  verified licence is a DECIDED line or a `docs/` file, not a spend line, unless it still bills.
- `writing`: `canon` is every ESTABLISHED fact the prose must honour; `threads` every PLANTED
  setup with its intended payoff.
- `research`: `claims` is every claim cited so far, VERIFIED or UNVERIFIED, with its source.

If a project genuinely has nothing in flight, leave the head with its header only; the grep
still returns nothing, which is the answer.

## Step 4: the hazards block

The init appends an empty `## Hazards` block to `CLAUDE.md` if there was none. Fill it from the
peeled lessons and the old `CLAUDE.md`: every system whose failure is felt outside the repo
(cloud billing, DNS, deploys, firmware, hardware motion, payments). One line each:
`- <system> -- <what breaks> -- GUARD: confirm-first | pre-approved <YYYY-MM-DD> | never`.

## Step 5: verify

The budget hook is `ledger check`, shipped by the plugin; it reads `ledger.toml`, so every head
the profile declares is already covered and there is nothing to extend. Verify:

- `ledger status .` shows every head PASS and no `none` row (a declared head that does not exist).
- `ledger lint .` reports 0 findings: budgets, the single `## ACTIVE` block of 25 lines or fewer,
  every line's date, `[keyword]`, status and required fields (`over:` and `reopen if:` on a
  DECIDED line), no relative dates.
- `grep -c '^## Ledger rules' CLAUDE.md` and `grep -c '^## Hazards' CLAUDE.md` are both 1.
- Run `/ledger:cont` in a fresh session and confirm it reports every head PASS and restates the
  hazards.

Commit `tasks/`, `CLAUDE.md` and `.gitignore` together, message naming the legacy-migration
files so the peeled content is findable from the log.
