#!/bin/sh
# Hook launcher: run bin/ledger with the first Python >= 3.11 found (tomllib).
# A hook must never break a session: with no suitable Python it exits 0 silently.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
for py in python3.14 python3.13 python3.12 python3.11 /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
  if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    exec "$py" "$ROOT/bin/ledger" "$@"
  fi
done
exit 0
