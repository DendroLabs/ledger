"""Tests for the editing and hook commands: add, peel, brief, grep, check, migrate, config.

Every test works on a temp copy of a fixture; the fixtures on disk are never modified.
Run: python3 -m unittest discover -s tests -v
"""
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from test_ledger import FIX, TODAY, ledger, run


def copy(name):
    tmp = tempfile.mkdtemp()
    shutil.copytree(os.path.join(FIX, name), tmp, dirs_exist_ok=True)
    return tmp


def cat(tmp, rel):
    with open(os.path.join(tmp, rel)) as f:
        return f.read()


class Add(unittest.TestCase):
    def setUp(self):
        self.tmp = copy("clean")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_decision_lands_in_active_with_todays_date(self):
        rc, out = run("add", "decisions", "can", "DECIDED CAN at 500 kbit",
                      "-- over: 1 Mbit -- why: cable length -- reopen if: boards move closer", "--dir", self.tmp)
        self.assertEqual(rc, 0, out)
        text = cat(self.tmp, "tasks/decisions.md")
        line = "- 2026-10-09 [can] DECIDED: CAN at 500 kbit -- over: 1 Mbit -- why: cable length -- reopen if: boards move closer"
        self.assertIn(line, text)
        active = text.split("## Active")[1].split("## Parked")[0]
        self.assertIn(line, active)
        rc, lint_out = run("lint", self.tmp)
        self.assertEqual(rc, 0, lint_out)

    def test_parked_lands_in_parked_section(self):
        rc, out = run("add", "decisions", "wifi", "PARKED ESP32 wifi bring-up",
                      "-- est. was 1 day, became 4 -- stopped because flaky antenna -- reopen if: new module", "--dir", self.tmp)
        self.assertEqual(rc, 0, out)
        text = cat(self.tmp, "tasks/decisions.md")
        self.assertIn("[wifi] PARKED", text.split("## Parked")[1])

    def test_refuses_missing_field_and_writes_nothing(self):
        before = cat(self.tmp, "tasks/decisions.md")
        rc, out = run("add", "decisions", "can", "DECIDED CAN at 500 kbit -- why: cable", "--dir", self.tmp)
        self.assertEqual(rc, 1)
        self.assertIn("REFUSED FIELD DECIDED line lacks 'over:'", out)
        self.assertIn("REFUSED FIELD DECIDED line lacks 'reopen if:'", out)
        self.assertEqual(before, cat(self.tmp, "tasks/decisions.md"))

    def test_refuses_duplicate(self):
        before = cat(self.tmp, "tasks/decisions.md")
        rc, out = run("add", "decisions", "psu", "DECIDED: 24V Mean Well LRS-350",
                      "-- over: anything -- why: again -- reopen if: never", "--dir", self.tmp)
        self.assertEqual(rc, 1)
        self.assertIn("DUPLICATE tasks/decisions.md:7", out)
        self.assertEqual(before, cat(self.tmp, "tasks/decisions.md"))

    def test_part_goes_under_on_order_and_bumps_as_of(self):
        rc, out = run("add", "parts", "fuse", "ORDERED 5x 3A fuse -- Digikey 7654321 -- ETA 2026-10-20", "--dir", self.tmp)
        self.assertEqual(rc, 0, out)
        text = cat(self.tmp, "tasks/parts.md")
        self.assertIn("As of: 2026-10-09", text)
        self.assertIn("- 2026-10-09 [fuse] ORDERED: 5x 3A fuse -- Digikey 7654321 -- ETA 2026-10-20", text.split("## On order")[1])

    def test_unknown_ledger(self):
        rc, out = run("add", "envs", "prod", "LIVE v1", "--dir", self.tmp)
        self.assertEqual(rc, 2)
        self.assertIn("no ledger 'envs'", out)

    def test_lesson_appends_to_active_and_caps_at_25(self):
        rc, out = run("add", "lessons", "git", "never force-push main -> history/lessons/x.md", "--dir", self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertIn("- 2026-10-09 [git] never force-push main -> history/lessons/x.md", cat(self.tmp, "tasks/lessons.md"))
        for i in range(30):
            rc, out = run("add", "lessons", "k%d" % i, "rule number %d" % i, "--dir", self.tmp)
            if rc:
                break
        self.assertEqual(rc, 1)
        self.assertIn("REFUSED ACTIVE-COUNT 25", out)


class Peel(unittest.TestCase):
    def setUp(self):
        self.tmp = copy("clean")
        with open(os.path.join(self.tmp, "tasks", "parts.md"), "a") as f:
            f.write("\n## On hand, not yet installed\n\n- 2026-09-01 [fuse] 5x 3A fuse -- Digikey 1 -- ETA 2026-09-05 -- INSTALLED\n")
        with open(os.path.join(self.tmp, "tasks", "todo.md"), "a") as f:
            f.write("- [x] a finished thing\n")
        with open(os.path.join(self.tmp, "tasks", "lessons.md"), "a") as f:
            f.write("- 2026-08-01 [old] an expired lesson -> history/lessons/old.md\n")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_dry_run_changes_nothing(self):
        before = {r: cat(self.tmp, r) for r in ("tasks/parts.md", "tasks/todo.md", "tasks/lessons.md")}
        rc, out = run("peel", "-n", self.tmp)
        self.assertEqual(rc, 0)
        self.assertIn("would move tasks/parts.md -> history/parts/2026-10-09-peel.md (1 line)", out)
        self.assertIn("3 lines to move", out)
        for r, t in before.items():
            self.assertEqual(t, cat(self.tmp, r))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "history", "parts")))

    def test_moves_verbatim_and_heads_shrink(self):
        rc, out = run("peel", self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertIn("3 lines moved", out)
        self.assertIn("- 2026-09-01 [fuse] 5x 3A fuse -- Digikey 1 -- ETA 2026-09-05 -- INSTALLED",
                      cat(self.tmp, "history/parts/2026-10-09-peel.md"))
        self.assertNotIn("INSTALLED", cat(self.tmp, "tasks/parts.md"))
        self.assertIn("- [x] a finished thing", cat(self.tmp, "history/todo/2026-10-09-peel.md"))
        self.assertNotIn("[x]", cat(self.tmp, "tasks/todo.md"))
        self.assertIn("[old]", cat(self.tmp, "history/lessons/2026-10-09-peel.md"))
        self.assertNotIn("[old]", cat(self.tmp, "tasks/lessons.md"))
        self.assertIn("[pio]", cat(self.tmp, "tasks/lessons.md"))  # 8 days old, survives
        rc, out = run("lint", self.tmp)
        self.assertEqual(rc, 0, out)


class Brief(unittest.TestCase):
    def test_packet_order_and_scope(self):
        rc, out = run("brief", os.path.join(FIX, "clean"))
        self.assertEqual(rc, 0)
        # Dashboard first: Claude Code shows only a 2 KB preview of a hook stdout over ~10 KB.
        order = ["===== dashboard", "===== continue.txt", "===== history/continue/2026-10-07-bench.md",
                 "===== tasks/todo.md", "===== tasks/lessons.md (ACTIVE only)", "===== tasks/decisions.md",
                 "===== tasks/parts.md", "===== CLAUDE.md Hazards", "BRIEF SIZE:"]
        pos = [out.index(s) for s in order]
        self.assertEqual(pos, sorted(pos))
        head = out.encode()[:2048].decode(errors="ignore")
        self.assertIn("CLI: ", head)
        self.assertIn("===== continue.txt =====", head)
        self.assertIn("bench 24V rail", out)
        self.assertNotIn("# Lessons", out)  # preamble of lessons is not in the packet


class Grep(unittest.TestCase):
    def test_synonym_expands(self):
        rc, out = run("grep", "power supply", os.path.join(FIX, "clean"))
        self.assertEqual(rc, 0, out)
        self.assertIn("tasks/decisions.md:7:", out)
        self.assertIn("for mean well | power supply | psu", out)

    def test_no_hit_exits_1(self):
        rc, out = run("grep", "zzzz", os.path.join(FIX, "clean"))
        self.assertEqual(rc, 1)


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = copy("clean")
        self.state = os.path.join(self.tmp, "state.json")
        ledger.STATE = self.state

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def hook(self):
        out = io.StringIO()
        rc = ledger.main(["--today", TODAY, "check"], out=out, err=io.StringIO(),
                         stdin=io.StringIO(json.dumps({"cwd": self.tmp})))
        self.assertEqual(rc, 0)  # never a hook error on the user's screen
        if not out.getvalue():
            return ""
        return json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"]

    def grow(self, line, times=1):
        with open(os.path.join(self.tmp, "tasks", "decisions.md"), "a") as f:
            f.write(line * times)

    def test_silent_first_sighting_then_notes_on_growth(self):
        with open(os.path.join(self.tmp, "ledger.toml"), "a") as f:
            f.write("\n[auto]\npeel = false\n")
        self.grow("- 2026-10-01 [x] DECIDED: filler -- over: a -- why: b -- reopen if: c\n", 150)
        self.assertEqual(self.hook(), "")  # over budget but first sighting
        self.grow("- 2026-10-02 [y] DECIDED: one more -- over: a -- why: b -- reopen if: c\n")
        msg = self.hook()
        self.assertIn("LEDGER: tasks/decisions.md is", msg)
        self.assertIn("ledger peel -n", msg)
        self.assertIn("end your reply", msg)
        self.assertEqual(self.hook(), "")  # steady state is silent

    def test_auto_peel_is_the_default_and_goes_quiet(self):
        self.grow("- 2026-10-01 [x] SUPERSEDED: filler -- by: something newer\n", 150)
        self.assertEqual(self.hook(), "")
        self.grow("- 2026-10-02 [y] SUPERSEDED: one more -- by: something newer\n")
        msg = self.hook()
        self.assertIn("tidied itself", msg)
        self.assertNotIn("over its", msg)  # the peel brought it back under budget
        self.assertNotIn("SUPERSEDED", cat(self.tmp, "tasks/decisions.md"))
        self.assertIn("[y] SUPERSEDED: one more", cat(self.tmp, "history/decisions/%s-peel.md" % TODAY))

    def test_non_project_is_silent(self):
        other = tempfile.mkdtemp()
        try:
            rc = ledger.main(["check"], out=io.StringIO(), err=io.StringIO(),
                             stdin=io.StringIO(json.dumps({"cwd": other})))
            self.assertEqual(rc, 0)
        finally:
            shutil.rmtree(other)


class Init(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_software_profile_gets_its_heads_and_a_rendered_rules_block(self):
        rc, out = run("init", "--profile", "software", self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertIn("(profile software)", out)
        self.assertEqual(sorted(os.listdir(os.path.join(self.tmp, "tasks"))),
                         ["decisions.md", "envs.md", "lessons.md", "spend.md", "todo.md"])
        self.assertEqual(sorted(os.listdir(os.path.join(self.tmp, "history"))),
                         ["continue", "decisions", "envs", "lessons", "spend", "todo"])
        self.assertIn('profile = "software"', cat(self.tmp, "ledger.toml"))
        claude = cat(self.tmp, "CLAUDE.md")
        self.assertTrue(claude.startswith("# %s -- working rules" % os.path.basename(self.tmp)), claude[:60])
        self.assertIn("-> `tasks/decisions.md` -> `tasks/envs.md` -> `tasks/spend.md`.", claude)
        self.assertIn("- Before deploying: `grep -i '<keyword>' tasks/envs.md`. A line still LIVE or STAGED binds.", claude)
        self.assertIn("- Before renting, training, or buying: `grep -i '<keyword>' tasks/spend.md`. "
                      "A line still RUNNING or BILLING binds.", claude)
        self.assertIn("Budgets: todo 8 KB, lessons 6 KB, decisions 8 KB, envs 4 KB, spend 4 KB, continue 2 KB.", claude)
        self.assertNotIn("parts", claude)
        self.assertNotIn("{{", claude)
        self.assertIn("updated 2026-10-09", cat(self.tmp, "continue.txt"))
        self.assertIn("As of: 2026-10-09", cat(self.tmp, "tasks/spend.md"))
        rc, out = run("lint", self.tmp)
        self.assertEqual(rc, 0, out)

    def test_every_profile_inits_clean(self):
        for profile in sorted(ledger.PROFILES):
            d = tempfile.mkdtemp()
            try:
                rc, out = run("init", "--profile", profile, d)
                self.assertEqual(rc, 0, (profile, out))
                rc, out = run("lint", d)
                self.assertEqual(rc, 0, (profile, out))
                rc, out = run("status", d)
                self.assertIn("profile %s" % profile, out)
                self.assertNotIn("| none", out, (profile, out))  # every declared head exists
                self.assertNotIn("{{", cat(d, "CLAUDE.md"))
            finally:
                shutil.rmtree(d)

    def test_existing_manifest_and_claude_md_are_kept_and_extended(self):
        with open(os.path.join(self.tmp, "ledger.toml"), "w") as f:
            f.write('[project]\nname = "novel"\nprofile = "writing"\n')
        with open(os.path.join(self.tmp, "CLAUDE.md"), "w") as f:
            f.write("# My novel\n\nKeep this line.\n\n## Hazards\n\n- the live site -- goes down -- GUARD: never\n")
        rc, out = run("init", self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertIn("(profile writing)", out)
        self.assertIn("kept:    ledger.toml", out)
        self.assertIn("kept:    CLAUDE.md", out)
        self.assertIn("added:   CLAUDE.md (appended '## Ledger rules' block)", out)
        self.assertEqual(sorted(os.listdir(os.path.join(self.tmp, "tasks"))),
                         ["canon.md", "decisions.md", "lessons.md", "threads.md", "todo.md"])
        claude = cat(self.tmp, "CLAUDE.md")
        self.assertTrue(claude.startswith("# My novel\n\nKeep this line."))
        self.assertEqual(claude.count("## Hazards"), 1)
        self.assertEqual(claude.count("## Ledger rules"), 1)
        self.assertIn("GUARD: never", claude)
        self.assertIn("- Before writing a fact about a character, place, or thing: `grep -i '<keyword>' tasks/canon.md`."
                      " A line still ESTABLISHED binds.", claude)
        self.assertIn("Budgets: todo 8 KB, lessons 6 KB, decisions 8 KB, canon 8 KB, threads 4 KB, continue 2 KB.", claude)
        rc, out = run("init", self.tmp)  # a second run adds nothing
        self.assertEqual(rc, 0, out)
        self.assertNotIn("added:", out)
        rc, out = run("init", "--profile", "core", self.tmp)  # a conflicting flag refuses
        self.assertEqual(rc, 2, out)
        self.assertIn("already declares profile 'writing'", out)

    def test_git_repo_gets_gitignore_and_untracked_artifacts(self):
        if shutil.which("git") is None:
            self.skipTest("no git")
        git = lambda *a: subprocess.run(["git", "-C", self.tmp, *a], capture_output=True, text=True)
        git("init", "-q")
        os.makedirs(os.path.join(self.tmp, "history", "continue"))
        with open(os.path.join(self.tmp, "continue.txt"), "w") as f:
            f.write("# CONTINUE (pointer) -- updated 2026-10-01\n\nHANDOFF: history/continue/x.md\n")
        with open(os.path.join(self.tmp, "history", "continue", "x.md"), "w") as f:
            f.write("old handoff\n")
        git("add", "-A")
        self.assertIn("continue.txt", git("ls-files").stdout)
        rc, out = run("init", self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertIn("kept:    continue.txt", out)
        self.assertIn(".gitignore (appended /continue.txt, /history/)", out)
        self.assertIn("git rm --cached continue.txt", out)
        self.assertIn("git rm --cached history", out)
        tracked = git("ls-files").stdout
        self.assertNotIn("continue.txt", tracked)
        self.assertNotIn("history/", tracked)
        self.assertIn("/history/", cat(self.tmp, ".gitignore").splitlines())
        self.assertEqual(cat(self.tmp, "history/continue/x.md"), "old handoff\n")  # untracked, not deleted


class Migrate(unittest.TestCase):
    BIG = "# Lessons\n\n" + "- an old lesson with no structure\n" * 900

    def test_dry_run_reports_and_writes_nothing(self):
        tmp = copy("bad")
        try:
            with open(os.path.join(tmp, "tasks", "lessons.md"), "w") as f:
                f.write(self.BIG)
            before = sorted(os.listdir(os.path.join(tmp, "tasks")))
            rc, out = run("migrate", "--dry-run", tmp)
            self.assertEqual(rc, 0, out)
            self.assertIn("tasks/lessons.md is", out)
            self.assertIn("legacy peel, whole file verbatim into history/lessons/2026-10-09-legacy-migration.md", out)
            self.assertIn("1 done items", out)
            self.assertIn("no tasks/rig.md: create it", out)
            self.assertIn("CLAUDE.md lacks '## Ledger rules'", out)
            self.assertIn("Nothing written.", out)
            self.assertEqual(before, sorted(os.listdir(os.path.join(tmp, "tasks"))))
            rc, out = run("migrate", tmp)
            self.assertEqual(rc, 2)
        finally:
            shutil.rmtree(tmp)

    def test_apply_copies_whole_files_verbatim_and_resets_only_legacy_heads(self):
        tmp = copy("bad")
        try:
            with open(os.path.join(tmp, "tasks", "lessons.md"), "w") as f:
                f.write(self.BIG)
            todo_before = cat(tmp, "tasks/todo.md")
            rc, out = run("migrate", "--apply", tmp)
            self.assertEqual(rc, 0, out)
            self.assertEqual(cat(tmp, "history/lessons/2026-10-09-legacy-migration.md"), self.BIG)
            self.assertIn("MOVED tasks/lessons.md (", out)
            self.assertIn("## ACTIVE", cat(tmp, "tasks/lessons.md"))
            self.assertEqual(cat(tmp, "tasks/todo.md"), todo_before)  # not legacy: left for peel
            self.assertNotIn("MOVED tasks/todo.md", out)
            self.assertTrue(os.path.isfile(os.path.join(tmp, "tasks", "rig.md")))  # init ran
            self.assertIn("## Ledger rules", cat(tmp, "CLAUDE.md"))
            self.assertIn("1 head peeled.", out)
            with open(os.path.join(tmp, "tasks", "lessons.md"), "w") as f:
                f.write(self.BIG)  # same day again: the copy exists, so refuse to clobber it
            rc, out = run("migrate", "--apply", tmp)
            self.assertEqual(rc, 0, out)
            self.assertIn("SKIP  tasks/lessons.md", out)
            self.assertEqual(cat(tmp, "tasks/lessons.md"), self.BIG)
        finally:
            shutil.rmtree(tmp)

    def test_apply_turns_a_self_contained_continue_into_the_handoff(self):
        tmp = tempfile.mkdtemp()
        try:
            body = "# CONTINUE\n\nWe were halfway through the bench test; the 24V rail is wired.\n"
            with open(os.path.join(tmp, "continue.txt"), "w") as f:
                f.write(body)
            rc, out = run("migrate", "--apply", "--profile", "hardware", tmp)
            self.assertEqual(rc, 0, out)
            self.assertEqual(cat(tmp, "history/continue/2026-10-09-legacy-migration.md"), body)
            cont = cat(tmp, "continue.txt")
            self.assertIn("updated 2026-10-09", cont)
            self.assertIn("HANDOFF: history/continue/2026-10-09-legacy-migration.md", cont)
            self.assertIn('profile = "hardware"', cat(tmp, "ledger.toml"))
            rc, out = run("lint", tmp)
            self.assertEqual(rc, 0, out)
        finally:
            shutil.rmtree(tmp)


class Config(unittest.TestCase):
    def test_decider_modes(self):
        tmp = copy("clean")
        cfg = os.path.join(tmp, "config.toml")
        old = ledger.CONFIG
        try:
            ledger.CONFIG = cfg  # absent
            rc, out = run("status", tmp)
            self.assertIn("decider off", out)
            with open(os.path.join(tmp, "ledger.toml"), "a") as f:
                f.write("\n[decider]\nenabled = true\n")
            with open(os.path.join(tmp, "ledger.toml")) as f:
                text = f.read().replace("[decider]\nenabled = false\n", "")
            with open(os.path.join(tmp, "ledger.toml"), "w") as f:
                f.write(text)
            rc, out = run("status", tmp)
            self.assertIn("enabled, no backend in", out)
            self.assertIn("-> grep", out)
            with open(cfg, "w") as f:
                f.write('[decider]\nbase_url = "http://localhost:8008/v1"\napi_key_env = "LEDGER_TEST_KEY"\nmodel = "von"\n')
            os.environ.pop("LEDGER_TEST_KEY", None)
            rc, out = run("status", tmp)
            self.assertIn("decider http://localhost:8008/v1 (LEDGER_TEST_KEY UNSET)", out)
            os.environ["LEDGER_TEST_KEY"] = "x"
            rc, out = run("status", tmp)
            self.assertIn("(LEDGER_TEST_KEY set)", out)
        finally:
            ledger.CONFIG = old
            os.environ.pop("LEDGER_TEST_KEY", None)
            shutil.rmtree(tmp)


class Decider(unittest.TestCase):
    """`ledger decider`: the per-project flag, the global backend, and the one-time grep-only hint."""

    def setUp(self):
        self.tmp = copy("clean")
        self.cfg = os.path.join(self.tmp, "config.toml")
        self.old = (ledger.CONFIG, ledger.STATE)
        ledger.CONFIG, ledger.STATE = self.cfg, os.path.join(self.tmp, "state.json")

    def tearDown(self):
        ledger.CONFIG, ledger.STATE = self.old
        os.environ.pop("LEDGER_TEST_KEY", None)
        shutil.rmtree(self.tmp)

    def test_on_and_off_change_only_the_flag(self):
        before = cat(self.tmp, "ledger.toml")
        self.assertIn("enabled = false", before)
        rc, out = run("decider", "on", "--dir", self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertIn("no backend is configured", out)
        self.assertEqual(cat(self.tmp, "ledger.toml"), before.replace("enabled = false", "enabled = true"))
        self.assertTrue(ledger.Manifest(self.tmp).decider)
        rc, out = run("decider", "off", "--dir", self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertIn("grep-only; nothing leaves the machine", out)
        self.assertEqual(cat(self.tmp, "ledger.toml"), before)

    def test_on_adds_the_section_when_missing(self):
        text = cat(self.tmp, "ledger.toml").replace("[decider]\nenabled = false\n", "")
        with open(os.path.join(self.tmp, "ledger.toml"), "w") as f:
            f.write(text)
        rc, out = run("decider", "on", "--dir", self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertTrue(ledger.Manifest(self.tmp).decider)
        self.assertIn("[synonyms]", cat(self.tmp, "ledger.toml"))  # the rest of the manifest survives
        rc, out = run("lint", self.tmp)
        self.assertEqual(rc, 0, out)

    def test_set_backs_up_and_writes_the_backend(self):
        with open(self.cfg, "w") as f:
            f.write('# old\n[decider]\nbase_url = "http://old:1/v1"\napi_key_env = "OLD"\n')
        rc, out = run("decider", "set", "--dir", self.tmp)
        self.assertEqual(rc, 2, out)  # both flags required
        rc, out = run("decider", "set", "--base-url", "http://localhost:8008/v1", "--api-key-env", "LEDGER_TEST_KEY",
                      "--model", "von", "--dir", self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertEqual(cat(self.tmp, "config.toml.bak-2026-10-09"),
                         '# old\n[decider]\nbase_url = "http://old:1/v1"\napi_key_env = "OLD"\n')
        b = ledger.decider_backend()
        self.assertEqual((b["base_url"], b["api_key_env"], b["model"], b["timeout_ms"]),
                         ("http://localhost:8008/v1", "LEDGER_TEST_KEY", "von", 800))
        self.assertIn("(UNSET)", out)
        self.assertIn("export LEDGER_TEST_KEY", out)
        self.assertIn("No project sends anything until", out)
        rc, out = run("decider", "status", "--dir", self.tmp)
        self.assertIn("backend: http://localhost:8008/v1 model von", out)
        self.assertIn("enabled = false -> off", out)
        rc, out = run("decider", "on", "--dir", self.tmp)
        self.assertIn("will be POSTed to http://localhost:8008/v1", out)
        rc, out = run("status", self.tmp)
        self.assertIn("decider http://localhost:8008/v1 (LEDGER_TEST_KEY UNSET)", out)

    def test_brief_hints_grep_only_once_per_machine(self):
        rc, out = run("brief", self.tmp)
        self.assertEqual(rc, 0)
        self.assertIn("Surfacing is grep-only", out)
        self.assertLess(out.index("Surfacing is grep-only"), out.index("===== continue.txt"))
        rc, out = run("brief", self.tmp)
        self.assertNotIn("Surfacing is grep-only", out)
        self.assertIn("decider-hint", cat(self.tmp, "state.json"))

    def test_brief_says_auto_peel_is_on_once_per_machine(self):
        rc, out = run("brief", self.tmp)
        self.assertIn("Auto peel is on", out)
        self.assertIn("peel = false", out)
        rc, out = run("brief", self.tmp)
        self.assertNotIn("Auto peel is on", out)
        rc, out = run("decider", "set", "--base-url", "http://localhost:8008/v1", "--api-key-env", "LEDGER_TEST_KEY",
                      "--dir", self.tmp)
        os.remove(os.path.join(self.tmp, "state.json"))
        rc, out = run("brief", self.tmp)
        self.assertNotIn("Surfacing is grep-only", out)  # a configured backend never hints


class SurfaceDecider(unittest.TestCase):
    """--decider against a fake backend on 127.0.0.1. Prompt P scores nothing in grep mode, so any
    output on it proves the decider ran. Every failure path must fall back to grep and say why."""
    P = "hello there friend"

    @classmethod
    def setUpClass(cls):
        import http.server
        import threading

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                self.server.requests.append((self.path, dict(self.headers), body))
                if self.server.reply:
                    status, resp = self.server.reply
                else:
                    status, resp = 200, {"model": "jev-test", "answers": {
                        k: {"type": "noul", "noul": 0.9 if "PARKED" in q["instructions"]["ledger_line"] else 0.1}
                        for k, q in body["questions"].items()}}
                data = json.dumps(resp).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        cls.srv.requests, cls.srv.reply = [], None
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.thread.join(5)

    def setUp(self):
        from unittest import mock
        self.srv.requests.clear()
        self.srv.reply = None
        self.tmp = copy("clean")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.enable(self.tmp)
        self.cfg = os.path.join(self.tmp, "config.toml")
        self.write_cfg("http://127.0.0.1:%d/v1" % self.srv.server_address[1])
        old = ledger.CONFIG
        ledger.CONFIG = self.cfg
        self.addCleanup(setattr, ledger, "CONFIG", old)
        env = mock.patch.dict(os.environ, {"LEDGER_TEST_KEY": "testkey", "no_proxy": "127.0.0.1"})
        env.start()
        self.addCleanup(env.stop)

    def enable(self, tmp):
        p = os.path.join(tmp, "ledger.toml")
        with open(p) as f:
            t = f.read()
        with open(p, "w") as f:
            f.write(t.replace("enabled = false", "enabled = true"))

    def write_cfg(self, base_url):
        with open(self.cfg, "w") as f:
            f.write('[decider]\nbase_url = "%s"\napi_key_env = "LEDGER_TEST_KEY"\nmodel = "jev-test"\n' % base_url)

    def go(self, prompt=None, root=None):
        return run("surface", "--decider", prompt or self.P, "--dir", root or self.tmp)

    def test_request_shape_and_output(self):
        rc, out = self.go()
        self.assertEqual(rc, 0)
        self.assertEqual(len(self.srv.requests), 1)
        path, hdr, body = self.srv.requests[0]
        self.assertEqual(path, "/v1/systemone")
        self.assertEqual(hdr["Authorization"], "Bearer testkey")
        self.assertEqual(hdr["Content-Type"], "application/json")
        self.assertEqual(body["state"], self.P)
        self.assertEqual(body["model"], "jev-test")
        cands = ledger.candidates(ledger.Manifest(self.tmp), self.tmp)
        self.assertEqual(len(body["questions"]), len(cands))
        self.assertEqual(len(cands), 4)
        texts = set()
        for q in body["questions"].values():
            self.assertEqual(q["type"], "noul")
            self.assertEqual(set(q["criteria"]), {"true", "false"})
            self.assertEqual(set(q["instructions"]), {"ledger_line", "question"})
            texts.add(q["instructions"]["question"])
        self.assertEqual(len(texts), 2)  # the hazard question differs from the line question
        self.assertIn("(decider jev-test)", out)
        self.assertIn("  0.90  tasks/decisions.md:11  - 2026-09-20 [can] PARKED", out)
        self.assertNotIn("[psu]", out)

    def test_below_threshold_is_silent(self):
        self.srv.reply = (200, {"model": "jev-test", "answers": {
            "q%d" % i: {"type": "noul", "noul": 0.1} for i in range(4)}})
        self.assertEqual(self.go(), (0, ""))

    def test_threshold_boundary_and_sort(self):
        self.srv.reply = (200, {"model": "jev-test", "answers": {
            "q0": {"type": "noul", "noul": 0.7}, "q1": {"type": "noul", "noul": 0.69},
            "q2": {"type": "noul", "noul": 0.95}, "q3": {"type": "noul", "noul": 0.8}}})
        rc, out = self.go()
        lines = out.splitlines()[1:]
        self.assertEqual([l.split()[0] for l in lines], ["0.95", "0.80", "0.70"])

    def test_no_words_skips_request(self):
        self.assertEqual(self.go("ok do it"), (0, ""))
        self.assertEqual(self.srv.requests, [])

    def hook(self, root):
        out = io.StringIO()
        rc = ledger.main(["--today", TODAY, "surface", "--hook"], out=out, err=io.StringIO(),
                         stdin=io.StringIO(json.dumps({"cwd": root, "prompt": "reopen the CAN bus question"})))
        self.assertEqual(rc, 0)
        return out.getvalue()

    def test_hook_uses_decider_when_project_enabled(self):
        out = self.hook(self.tmp)
        self.assertIn("(decider jev-test)", out)
        self.assertIn("[can] PARKED", out)
        self.assertEqual(len(self.srv.requests), 1)

    def test_hook_stays_grep_when_project_disabled(self):
        out = self.hook(os.path.join(FIX, "clean"))
        self.assertIn("(grep mode)", out)
        self.assertNotIn("fallback", out)
        self.assertIn("[can] PARKED", out)
        self.assertEqual(self.srv.requests, [])

    def test_unreachable_falls_back(self):
        import socket
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        self.write_cfg("http://127.0.0.1:%d/v1" % port)
        rc, out = self.go("should we switch the power supply to 12V?")
        self.assertIn("(grep mode, decider fallback: unreachable)", out)
        self.assertIn("tasks/decisions.md:7  - 2026-10-01 [psu] DECIDED", out)

    def test_project_disabled_falls_back(self):
        rc, out = self.go("should we switch the power supply to 12V?", os.path.join(FIX, "clean"))
        self.assertIn("(grep mode, decider fallback: project disabled)", out)
        self.assertEqual(self.srv.requests, [])

    def test_key_unset_falls_back(self):
        os.environ.pop("LEDGER_TEST_KEY")
        rc, out = self.go("should we switch the power supply to 12V?")
        self.assertIn("(grep mode, decider fallback: key unset)", out)
        self.assertEqual(self.srv.requests, [])

    def test_no_backend_falls_back(self):
        ledger.CONFIG = os.path.join(self.tmp, "absent.toml")
        rc, out = self.go("should we switch the power supply to 12V?")
        self.assertIn("(grep mode, decider fallback: no backend)", out)

    def test_http_429_falls_back(self):
        self.srv.reply = (429, {"error": "rate limited"})
        rc, out = self.go("should we switch the power supply to 12V?")
        self.assertIn("(grep mode, decider fallback: http 429)", out)

    def test_malformed_answers_fall_back(self):
        self.srv.reply = (200, {"model": "jev-test", "answers": {"q0": {"type": "noul", "noul": 0.9}}})
        rc, out = self.go("should we switch the power supply to 12V?")
        self.assertIn("(grep mode, decider fallback: bad response)", out)

    def test_fallback_with_no_grep_hits_is_silent(self):
        self.srv.reply = (429, {"error": "rate limited"})
        self.assertEqual(self.go(), (0, ""))


if __name__ == "__main__":
    unittest.main()


class Surface(unittest.TestCase):
    def test_keyword_and_synonym_hits(self):
        rc, out = run("surface", "should we switch the power supply to 12V?", "--dir", os.path.join(FIX, "clean"))
        self.assertEqual(rc, 0)
        self.assertIn("tasks/decisions.md:7  - 2026-10-01 [psu] DECIDED", out)
        self.assertIn("tasks/parts.md:7  - 2026-10-07 [psu]", out)
        self.assertIn("(grep mode)", out)

    def test_hazard_needs_two_shared_words(self):
        rc, out = run("surface", "energise the bench rail now", "--dir", os.path.join(FIX, "clean"))
        self.assertIn("CLAUDE.md:5 HAZARD", out)

    def test_silent_when_nothing_matches(self):
        rc, out = run("surface", "hello", "--dir", os.path.join(FIX, "clean"))
        self.assertEqual((rc, out), (0, ""))

    def test_active_lesson_surfaces_by_keyword_only(self):
        rc, out = run("surface", "the pio build picked the wrong board", "--dir", os.path.join(FIX, "clean"))
        self.assertIn("tasks/lessons.md:5  - 2026-10-01 [pio] PlatformIO silently ignores", out)
        self.assertIn("a lesson line is a rule from a past failure", out)
        rc, out = run("surface", "PlatformIO ignores the board key", "--dir", os.path.join(FIX, "clean"))
        self.assertEqual(out, "")  # shared words are not enough for a lesson; the keyword is the index

    def test_history_lessons_surface_newest_first_and_dedupe(self):
        tmp = copy("clean")
        try:
            hist = os.path.join(tmp, "history", "lessons")
            os.makedirs(hist)
            with open(os.path.join(hist, "2026-09-01-peel.md"), "w") as f:
                f.write("# peeled 2026-09-01\n\n"
                        "- 2026-08-20 [esptool] esptool needs --before default_reset on this board -> history/lessons/x.md\n"
                        "- 2026-10-01 [pio] PlatformIO silently ignores an unknown board key; assert on it -> history/lessons/2026-10-01-pio.md\n")
            with open(os.path.join(hist, "2026-09-15-flash-notes.md"), "w") as f:
                f.write("# 2026-09-15 flashing\n\n## [esptool] hold BOOT while esptool connects\n- prose detail that is not a candidate\n")
            rc, out = run("surface", "flash it with esptool", "--dir", tmp)
            self.assertEqual(rc, 0)
            lines = [l for l in out.splitlines() if "esptool" in l]
            self.assertEqual(len(lines), 2, out)
            self.assertIn("history/lessons/2026-09-15-flash-notes.md:3  ## [esptool] hold BOOT", lines[0])  # newest file first
            self.assertIn("history/lessons/2026-09-01-peel.md:3  - 2026-08-20 [esptool]", lines[1])
            self.assertNotIn("prose detail", out)
            rc, out = run("surface", "pio board", "--dir", tmp)
            self.assertEqual(out.count("[pio]"), 1, out)  # the ACTIVE copy wins; the peeled duplicate is dropped
            self.assertIn("tasks/lessons.md:5", out)
        finally:
            shutil.rmtree(tmp)

    def test_compound_keyword_matches_when_every_part_is_in_the_prompt(self):
        tmp = copy("clean")
        try:
            with open(os.path.join(tmp, "tasks", "lessons.md"), "a") as f:
                f.write("- 2026-10-02 [write-tool] the Write tool needs a Read first -> history/lessons/2026-10-02-write.md\n"
                        "- 2026-10-03 [ew-fetch] ew_fetch writes under research_output/; delete it -> history/lessons/x.md\n")
            rc, out = run("surface", "the write tool refused to save the file", "--dir", tmp)
            self.assertIn("[write-tool]", out)
            rc, out = run("surface", "write the file now", "--dir", tmp)
            self.assertNotIn("[write-tool]", out)  # one part alone is not a hit
            rc, out = run("surface", "why did ew_fetch leave files behind", "--dir", tmp)
            self.assertIn("[ew-fetch]", out)  # underscore spelling of the same compound
            rc, out = run("surface", "the EW fetch result was short", "--dir", tmp)
            self.assertIn("[ew-fetch]", out)  # a two-letter part matches as a whole word of the text
            rc, out = run("surface", "fetch the page", "--dir", tmp)
            self.assertNotIn("[ew-fetch]", out)
        finally:
            shutil.rmtree(tmp)

    def test_hook_mode_reads_prompt_and_cwd(self):
        out = io.StringIO()
        rc = ledger.main(["--today", TODAY, "surface", "--hook"], out=out, err=io.StringIO(),
                         stdin=io.StringIO(json.dumps({"cwd": os.path.join(FIX, "clean"),
                                                       "prompt": "reopen the CAN bus question"})))
        self.assertEqual(rc, 0)
        self.assertIn("[can] PARKED", out.getvalue())
        out = io.StringIO()
        rc = ledger.main(["surface", "--hook"], out=out, err=io.StringIO(),
                         stdin=io.StringIO(json.dumps({"cwd": tempfile.gettempdir(), "prompt": "psu"})))
        self.assertEqual((rc, out.getvalue()), (0, ""))


class BriefHook(unittest.TestCase):
    def test_over_budget_head_is_truncated_with_notice(self):
        tmp = copy("clean")
        try:
            with open(os.path.join(tmp, "tasks", "todo.md"), "a") as f:
                f.write("- [ ] filler\n" * 1000)
            out = io.StringIO()
            rc = ledger.main(["--today", TODAY, "brief", "--hook"], out=out, err=io.StringIO(),
                             stdin=io.StringIO(json.dumps({"cwd": tmp})))
            text = out.getvalue()
            self.assertEqual(rc, 0)
            self.assertIn("[OVER BUDGET: tasks/todo.md is", text)
            self.assertIn("Run: ledger migrate --dry-run]", text)
            self.assertLess(len(text), 20000)
            self.assertIn("BRIEF SIZE:", text)
        finally:
            shutil.rmtree(tmp)

    def test_silent_outside_a_project(self):
        out = io.StringIO()
        rc = ledger.main(["brief", "--hook"], out=out, err=io.StringIO(),
                         stdin=io.StringIO(json.dumps({"cwd": tempfile.gettempdir()})))
        self.assertEqual((rc, out.getvalue()), (0, ""))
