# Ledger

Continuity for long projects worked on with Claude Code. A handful of small, budgeted text files
in each project hold what a fresh session must not re-derive: the decisions already made, what is
on order or live or billing, the lessons that still bite, and where work stopped. Hooks read them
at the right moments, so the rules fire whether or not anyone remembers them.

The failure it prevents is the one every long project has: a decision made in month 3 gets
silently re-litigated in month 14, a part is ordered twice, a "quick" branch becomes the project,
and "the board arrives next week" sits unchanged for a season. Writing a fact down is
persistence. Having it read before the next choice is consistency. Ledger is built for the second.

## Install

Ledger is a Claude Code plugin. One install gives you the CLI, three hooks and three skills.
It needs Python 3.11 or newer on the PATH; nothing else.

```
/plugin install ledger --marketplace DendroLabs/ledger
```

Answer `y` to add the marketplace and pick the user scope. From then on, in any project folder
that has a ledger, every session starts with a status dashboard and a resume packet, every prompt
you type is checked against the project's binding lines, and every write is checked against the
head budgets. Projects without a ledger are left alone; the hooks are silent there.

Ledger tidies itself by default: when a head goes over budget, finished lines move to `history/`
on their own (auto peel). The first session after install says so once; see Budget enforcement
for the switch.

## Quick start

In a project folder, from a Claude Code prompt or a terminal (`<plugin root>` is the folder
`claude plugin list` reports under `Read from:`):

```
<plugin root>/ledger-init.sh --profile software .
```

Pick the profile that matches the project. Every profile keeps a decisions ledger; the others add
the ledgers that project type needs:

```
core        decisions only
hardware    + parts (on order), rig (what is flashed and wired)
software    + envs (what is live where), spend (what is billing)
writing     + canon (established facts), threads (planted setups)
research    + claims (what is cited, verified or not)
```

Init writes `ledger.toml`, the heads for that profile, their `history/` folders, and a
`CLAUDE.md` rules block rendered for the profile. It never overwrites an existing file, and in a
git repo it gitignores the two files that are session state rather than source. Then, once by
hand: put the project's real hazards into `CLAUDE.md`, and backfill `tasks/decisions.md` with the
decisions already made. That backfill is the step that pays for everything else.

Daily use is two skills:

- `/ledger:cont` at the start of a session. It reads the brief, checks the clock and the git
  state against the last handoff, restates the hazards, and resumes the work.
- `/ledger:updoc` at the end, before clearing context. It records the session's decisions,
  lessons and orders as ledger lines, writes the handoff, peels finished lines into history, and
  refuses to finish until the heads lint clean.

In between, each decision, order, lesson or parked branch is one line in the matching head, the
moment it happens. `ledger add` writes it with today's date and checks the shape.

## How binding lines reach the model

On every prompt, the UserPromptSubmit hook looks for ledger lines the prompt touches and prints
them above your message, so Claude sees "DECIDED: 24V rail" before it suggests 12V. Lessons ride
along: the ACTIVE block and every one-line entry or `## [keyword]` heading under `history/lessons/`
are matched by keyword, so a rule learned months ago surfaces the moment a prompt walks back into
it, without living in the daily read. Ledger lines have two ways to be matched, and you choose:

- **grep**, the default. Runs locally, sends nothing anywhere, needs no setup. It finds the
  right lines about half the time on the measured corpus and lets some noise through.
- **a decision model**, a Jev-compatible endpoint, hosted or on your own machine. It scores each
  open line against the prompt and was right about four times in five on the same corpus, silent
  on noise. The cost is that the prompt and the project's open ledger lines leave the machine for
  every prompt in a project that opts in.

Nothing is asked at install, because a plugin runs nothing at install. The first dashboard in a
project tells you surfacing is grep-only and names the opt-in. The choice is two plain files and
one command, changeable at any time without reinstalling:

```
ledger decider status             what is configured, globally and for this project
ledger decider set --base-url https://host/v1 --api-key-env MY_KEY [--model id]
                                  the backend, once per machine, in ~/.config/ledger/config.toml;
                                  the key itself stays in that environment variable
ledger decider on                 this project may send prompts; edits [decider] in its ledger.toml
ledger decider off                back to grep for this project; nothing leaves the machine
```

The flag is per project on purpose. A code repo and a manuscript with private text should not
share one setting. A project that is on but has no reachable backend, a missing key, a timeout or
a malformed answer falls back to grep and says so in the surfaced block's header.

## The file model

Two kinds of file. Heads are read in full on every resume and have hard byte budgets. History is
append-only dated detail that may grow without bound because it is never bulk-read.

```
+----------------------+--------+------------------------------------------------------------+
| Head (read on resume)| Budget | Holds                                                      |
+----------------------+--------+------------------------------------------------------------+
| continue.txt         |  2 KB  | pointer to the current handoff + a 2-4 line STATUS         |
| tasks/todo.md        |  8 KB  | open work only; done items are deleted, git keeps them     |
| tasks/lessons.md     |  6 KB  | ACTIVE block, <= 25 one-line rules, each with a [keyword]  |
| tasks/decisions.md   |  8 KB  | DECIDED lines (bind) + PARKED branches (stopping rules)    |
| tasks/<ledger>.md    |  4-8 KB| the profile's other ledgers: in-flight lines only          |
| CLAUDE.md            |  --    | the rules that must hold every run + the Hazards list      |
+----------------------+--------+------------------------------------------------------------+
| History (on demand)  |        |                                                            |
+----------------------+--------+------------------------------------------------------------+
| history/continue/    |  none  | full dated session handoffs                                |
| history/<head>/      |  none  | everything peeled out of a head, verbatim                  |
| docs/                |  none  | tracked why/how narratives, checklists, inventories        |
+----------------------+--------+------------------------------------------------------------+
```

`continue.txt` and `history/` are session working state, not source: init gitignores them.
`tasks/`, `docs/`, `ledger.toml` and `CLAUDE.md` are tracked.

Every ledger line is one fact, dated, with a `[keyword]` a future grep will hit, and a status
from that ledger's vocabulary:

```
decision  - 2026-10-09 [psu] DECIDED: 24V Mean Well LRS-350 -- over: 12V rail + boost -- why: fewer stages -- reopen if: steppers change to 12V-only
parked    - 2026-10-09 [can] PARKED: CAN bus between boards -- est. was 2 days, became 9 -- stopped because transceiver sourcing -- reopen if: a 3rd board is added
part      - 2026-10-09 [psu] 1x Mean Well LRS-350-24 -- Digikey 1234567 -- ETA 2026-10-14 -- ORDERED -- unblocks: bench power-up
env       - 2026-10-09 [api] staging API -- fly.io app x -- version: a1b2c3d -- LIVE -- deploy: fly deploy; verify: GET /health
lesson    - 2026-10-09 [pio] PlatformIO silently ignores an unknown board key; assert on it -> history/lessons/2026-10-09-pio-board-key.md
hazard    - bench 24V rail -- shorts the driver board if energised before the fuse is fitted -- GUARD: confirm-first
```

## The rules that make it bind

Init renders these into the project `CLAUDE.md`, so they load every session.

- Before any design choice, new or revisited, grep `tasks/decisions.md` for the keyword. A
  DECIDED line binds. To change it, add a new dated line; never edit the old one.
- Before the action each other ledger guards (ordering, deploying, renting, writing a canon fact),
  grep that ledger. A line still in an open status binds.
- On the first failure of any attempt, before the second, grep `tasks/ history/ docs/` for the
  error, tool or file name. Apply any hit and cite the file.
- Every time-bound claim in a head carries an absolute date. Long jobs and orders are reported
  as start / as-of / ETA.
- A branch past 2x its original estimate stops and gets a PARKED line before you choose to push
  on or abandon it.
- Heads only shrink. New detail goes to `history/`; a done item is deleted from its head.

## The CLI

`bin/ledger` is one stdlib Python file. It does every mechanical part of the method so the
skills and hooks never do them by instruction: measure, lint, write a line, peel, brief. It never
rewrites a line it did not write. Every command takes an optional project directory and defaults
to the current one.

```
ledger init [--profile P] [DIR]  ledger.toml, the profile's heads, history/, CLAUDE.md blocks,
                                 gitignore; adds only what is missing (ledger-init.sh runs this)
ledger status [DIR]              dashboard: head sizes vs budget, open counts, overdue ETAs,
                                 stale parked branches, days since handoff, lint count
ledger status --all [DIR...]     one row per project (default: every sibling of the current folder)
ledger lint [DIR]                findings as file:line: CODE message; exit 1 if any
ledger add LEDGER KEYWORD "STATUS text -- field: v -- field: v" [--dir DIR]
                                 stamps today, checks the shape, refuses a duplicate, appends
                                 under the matching section; "ledger add lessons KW 'rule -> ref'"
ledger peel [-n] [DIR]           moves terminal-status lines, [x] todo items and expired ACTIVE
                                 lessons verbatim to history/<ledger>/<date>-peel.md; -n previews
ledger brief [DIR]               the resume packet: dashboard first, then continue, handoff, todo,
                                 lessons ACTIVE, every ledger, hazards; never reads history/ otherwise
ledger grep WORD [DIR]           search heads, history/ and docs/ with synonyms expanded
ledger surface "prompt text"     the ledger, hazard and lesson lines a prompt touches (grep mode);
                                 --decider scores ledger and hazard lines with the decision model,
                                 grep fallback; lessons are always matched by keyword, never sent
ledger decider status|on|off|set surfacing mode: see above
ledger migrate --dry-run [DIR]   the legacy migration plan (MIGRATION.md); writes nothing
ledger migrate --apply [--profile P] [DIR]
                                 init, then every legacy head (over 4x budget, lessons with no
                                 ACTIVE block, continue.txt with no HANDOFF) is copied WHOLE and
                                 verbatim to history/<ledger>/<date>-legacy-migration.md and reset
                                 to its template; nothing curated, nothing merely over budget touched
ledger check                     PostToolUse hook: stdin JSON; a note to Claude (never a hook error)
                                 when a head is over budget AND grew since last seen; silent otherwise
ledger --today YYYY-MM-DD ...    fixes the clock, for tests
```

Lint codes: BUDGET, DATE, RELDATE (a head says "next week"), SHAPE, STATUS, FIELD, TODO-DONE,
PARKED-HOME (a parked line in todo.md), ACTIVE-COUNT, LEGACY (no ACTIVE block), HANDOFF
(pointer to a missing file), MANIFEST. Findings are reports: nothing blocks a write. The one hard
gate is updoc, which does not print its end marker until `ledger lint` exits 0.

### The manifest, `ledger.toml`

Tracked, at the project root. Absent means profile `core`. A ledger is exactly five fields; the
CLI flags a sixth as a MANIFEST finding.

```
[project]
name = "driver-board"
profile = "hardware"          # core | hardware | software | writing | research

[decider]
enabled = false               # may this project send prompts to the decision model (default no)

[auto]
peel = true                   # move finished lines to history/ when a head goes over budget (default yes)

[synonyms]
psu = ["power supply", "mean well"]

[ledger.rig]                  # override or add a ledger; keys: file budget fields statuses binds
file = "tasks/rig.md"
budget = 4096
fields = []
statuses = { open = ["CURRENT"], terminal = ["REPLACED"] }
binds = "flashing, wiring, or powering up"
```

`fields` is a list applied to every line, or a table keyed by status (decisions requires `over:`,
`why:` and `reopen if:` on DECIDED, and `est. was`, `stopped because`, `reopen if:` on PARKED).

### The decision model, in detail

`ledger decider set` writes `~/.config/ledger/config.toml`:

```
[decider]
base_url = "https://host/v1"      # POST {base_url}/systemone; hosted, or a local Jev-compatible server
api_key_env = "MY_KEY"            # the key lives in that environment variable, never here
model = "jev-1.13.0"              # optional; pin a version once thresholds are tuned
timeout_ms = 800
```

Export the key in the shell that starts Claude Code, since the hooks inherit that environment,
and restart Claude Code after exporting. `ledger surface --decider "prompt"` then sends one POST:
the prompt is the `state`, with one `noul` question per open ledger line and Hazards bullet.
Lines scoring at or above 0.70 are listed with their score, at most 8.

The threshold comes from a measurement on 50 hand-labelled prompts against a project with 15
decisions and 5 hazards (model jev-1.13.0): grep scored precision 0.30, recall 0.98, F1 0.46 and
let 8 of 15 noise prompts through; the decider at 0.70 scored 0.72 / 0.91 / 0.80 and stayed
silent on all 15, median latency 188 ms. 0.70 rather than the best-F1 0.75 because a missed
binding line is the failure the hook exists to prevent. `docs/measure/run.py` repeats the
measurement on your own project: snapshot it, label a TSV of prompts, sweep thresholds.

## Existing projects

A project that already has a long `tasks/todo.md`, a lessons file nobody reads and decisions
scattered through chat follows `MIGRATION.md`. In short: `ledger migrate --dry-run` for the plan,
`ledger migrate --apply --profile P` to copy each oversized head whole and verbatim into
`history/` and reset it, then rebuild the open items and backfill the decisions by hand. Budget a
session for it; the decision backfill is the slow part and the valuable one.

## Budget enforcement

`ledger check` is the PostToolUse hook. It reads the manifest, so every declared ledger is
covered. A head is reported only when it is over budget AND grew since the hook last saw it, so
legacy projects stay quiet until someone grows a head, and the peel that fixes one is never
nagged. If a head is over budget, the fix is to peel, never to raise the budget.

Auto peel is on by default, so most of the time there is nothing to report: when a head goes
over budget, the hook moves what is finished by rule (ticked todo items, expired lessons, lines in
a terminal status), verbatim, into `history/`, and Claude mentions it in one line. The first
session after install says so once. To turn it off, in a project's `ledger.toml` or for every
project in `~/.config/ledger/config.toml`:

```
[auto]
peel = false                  # default true; the project file wins over the machine file
```

A line that needs judgment, such as a decision that may be done, is never moved without asking.
When only such lines are left, the report is a note to Claude, not an error on your screen:
Claude finishes what it was doing and ends its reply with one plain line saying which file is
over and what it proposes.

## What Ledger does not do

It is not a task manager, an issue tracker or a wiki. It will not remind you of anything by
itself. It is the minimum set of files that lets a session, human or model, that has forgotten
everything pick up the project cold and not undo a decision, re-order a part, or re-learn a
lesson.

## Developing Ledger

Clone the repo and add the checkout as a folder marketplace, so the plugin runs from your working
copy and edits land on `/reload-plugins` with no reinstall:

```
claude plugin marketplace add /path/to/your/checkout
claude plugin install ledger@ledger
python3 -m unittest discover -s tests -v
```

Tests copy a fixture project to a temp directory before editing it and point the config and state
paths at temp files, so nothing under your home directory is touched.

## License

MIT. See `LICENSE`.
