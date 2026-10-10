#!/bin/sh
# Drop the Ledger kit into a project directory. Never overwrites an existing file.
# Usage: ledger-init.sh [--profile core|hardware|software|writing|research] /path/to/project
# The work is `ledger init` in bin/ledger: it writes ledger.toml, the heads the profile declares,
# their history/ folders and a CLAUDE.md rules block rendered for that profile. This wrapper only
# finds a Python >= 3.11 (tomllib), the same way hooks/run.sh does.
HERE="$(cd "$(dirname "$0")" && pwd)"
for py in python3.14 python3.13 python3.12 python3.11 /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
  if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    exec "$py" "$HERE/bin/ledger" init "$@"
  fi
done
echo "ledger-init.sh: needs Python 3.11+ (tomllib); none found on PATH" >&2
exit 1
