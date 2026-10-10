Run the suite from the repo root:

    python3 -m unittest discover -s tests -v

Fixtures: tests/fixtures/clean lints with 0 findings; tests/fixtures/bad has one broken line per
rule. Tests copy a fixture to a temp dir before editing it and point LEDGER_STATE / LEDGER_CONFIG
at temp paths, so nothing under ~ is touched.
