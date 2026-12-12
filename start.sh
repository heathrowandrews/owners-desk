#!/bin/sh
set -eu
cd "$(dirname "$0")"
for interpreter in python3 python3.14 python3.13 python; do
    if "$interpreter" -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
        exec "$interpreter" -B desk.py "$@"
    fi
done
echo "Install Python 3.9 or later from python.org. Then open the launcher again." >&2
exit 1
