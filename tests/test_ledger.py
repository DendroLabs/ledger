"""Tests for bin/ledger: status and lint against the two fixture projects.

Run: python3 -m unittest discover -s tests -v
"""
import importlib.machinery
import importlib.util
import io
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, "..", "bin", "ledger")
FIX = os.path.join(HERE, "fixtures")
TODAY = "2026-10-09"

loader = importlib.machinery.SourceFileLoader("ledger_cli", BIN)
spec = importlib.util.spec_from_loader("ledger_cli", loader)
ledger = importlib.util.module_from_spec(spec)
loader.exec_module(ledger)
_SANDBOX = tempfile.mkdtemp()  # never read or write the developer's real ~/.config/ledger
ledger.CONFIG = os.path.join(_SANDBOX, "config.toml")
ledger.STATE = os.path.join(_SANDBOX, "state.json")


def run(*argv):
    out = io.StringIO()
    rc = ledger.main(["--today", TODAY, *argv], out=out)
    return rc, out.getvalue()


def codes(text):
    return [line.split()[1] for line in text.splitlines() if ": " in line and line.split(": ", 1)[1][:1].isupper()]


class CleanFixture(unittest.TestCase):
    def test_lint_is_clean(self):
        rc, out = run("lint", os.path.join(FIX, "clean"))
        self.assertEqual(rc, 0, out)
        self.assertIn("0 findings", out)

    def test_status_dashboard(self):
        rc, out = run("status", os.path.join(FIX, "clean"))
        self.assertEqual(rc, 0)
        self.assertIn("profile hardware, decider off", out)
        self.assertIn("| continue.txt", out)
        self.assertIn("PASS", out)
        self.assertNotIn("OVER", out)
        self.assertIn("updated 2026-10-07 (2 days ago)", out)
        self.assertIn("Decisions: 1 decided, 1 parked", out)
        self.assertIn("Parts: 1 ordered", out)
        self.assertIn("Hazards: 1", out)
        self.assertIn("Lint: 0 findings", out)
        cli = [l for l in out.splitlines() if l.startswith("CLI: ")]
        self.assertEqual(len(cli), 1)
        self.assertTrue(cli[0].endswith("/bin/ledger"), cli[0])  # skills read the CLI path from here
        self.assertNotIn("OVERDUE", out)  # ETA 2026-10-14 is in the future
        self.assertIn("| tasks/rig.md", out)  # declared by the profile, not yet created
        self.assertIn("none", out)


class BadFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rc, cls.out = run("lint", os.path.join(FIX, "bad"))

    def test_exit_code(self):
        self.assertEqual(self.rc, 1)

    def test_one_finding_per_rule(self):
        want = {
            "MANIFEST": "[ledger.parts] has a sixth field: colour",
            "DATE": "no 'updated YYYY-MM-DD'",
            "HANDOFF": "missing file history/continue/2026-10-01-missing.md",
            "RELDATE": "'next week'",
            "TODO-DONE": "tasks/todo.md:5:",
            "PARKED-HOME": "tasks/todo.md:10:",
            "SHAPE": "tasks/lessons.md:5:",
            "FIELD": "DECIDED line lacks 'over:'",
            "STATUS": "tasks/decisions.md:7:",
        }
        for code, frag in want.items():
            lines = [l for l in self.out.splitlines() if (" %s " % code) in l]
            self.assertTrue(lines, "no %s finding in:\n%s" % (code, self.out))
            self.assertTrue(any(frag in l for l in lines), "%s: wanted %r in %s" % (code, frag, lines))

    def test_bad_date_and_bad_shape_in_decisions(self):
        self.assertIn("tasks/decisions.md:6: DATE 2026-13-40 is not a real date", self.out)
        self.assertIn("tasks/decisions.md:8: SHAPE", self.out)
        self.assertIn("tasks/decisions.md:12: FIELD PARKED line lacks 'est. was'", self.out)

    def test_status_clock_facts(self):
        rc, out = run("status", os.path.join(FIX, "bad"))
        self.assertEqual(rc, 0)
        self.assertIn("OVERDUE  tasks/parts.md:7 [psu] ETA 2026-09-30, still ORDERED", out)
        self.assertIn("STALE    tasks/decisions.md:12 [can] parked 69 days", out)
        self.assertIn("updated: unknown", out)
        self.assertIn("Hazards: 0", out)


class Budgets(unittest.TestCase):
    def test_over_budget_head_is_reported_not_fatal(self):
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(os.path.join(FIX, "clean"), tmp, dirs_exist_ok=True)
            with open(os.path.join(tmp, "tasks", "todo.md"), "a") as f:
                f.write("- [ ] filler line to push the head over budget\n" * 200)
            rc, out = run("lint", tmp)
            self.assertEqual(rc, 1)
            self.assertIn("tasks/todo.md:-: BUDGET", out)
            rc, out = run("status", tmp)
            self.assertEqual(rc, 0)  # status never fails the caller
            self.assertIn("| tasks/todo.md", out)
            self.assertIn("OVER", out)
        finally:
            shutil.rmtree(tmp)


class NoManifest(unittest.TestCase):
    def test_core_profile_by_default(self):
        tmp = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(tmp, "tasks"))
            with open(os.path.join(tmp, "tasks", "todo.md"), "w") as f:
                f.write("# TODO\n\n## Open\n\n- [ ] one thing\n")
            rc, out = run("status", tmp)
            self.assertIn("profile core", out)
            self.assertIn("| tasks/decisions.md", out)
            self.assertNotIn("parts.md", out)
        finally:
            shutil.rmtree(tmp)


class StatusAll(unittest.TestCase):
    def test_fleet_table(self):
        rc, out = run("status", "--all", os.path.join(FIX, "clean"), os.path.join(FIX, "bad"), FIX)
        self.assertEqual(rc, 0)
        self.assertIn("| clean", out)
        self.assertIn("| bad", out)
        self.assertIn("2 projects", out)  # FIX itself is not a project


if __name__ == "__main__":
    unittest.main()
