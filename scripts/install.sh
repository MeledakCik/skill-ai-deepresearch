#!/usr/bin/env bash
set -euo pipefail
directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if python3 -c 'import sys; sys.exit(sys.version_info < (3, 12))' >/dev/null 2>&1; then
  exec python3 -B -X utf8 "$directory/install.py" "$@"
fi
exec python -B -X utf8 "$directory/install.py" "$@"
