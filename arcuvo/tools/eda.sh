#!/bin/bash
# Run one easyeda-pro CLI command, return its JSON envelope, then kill the client
# (the client prints its result but then hangs on a GTK2/3-vs-GTK4 conflict at exit).
# Usage: eda.sh [--wait SECONDS] <easyeda-pro args...>
WAIT=60
if [ "$1" = "--wait" ]; then WAIT=$2; shift 2; fi
OUT=$(mktemp -p "${TMPDIR:-/tmp}" eda.XXXXXX)
easyeda-pro "$@" >"$OUT" 2>&1 &
PID=$!
for ((i = 0; i < WAIT * 10; i++)); do
  if grep -q '^{"ok":' "$OUT"; then break; fi
  if ! kill -0 $PID 2>/dev/null; then break; fi
  sleep 0.1
done
kill -9 $PID 2>/dev/null
wait $PID 2>/dev/null
grep -v -E 'Gtk-ERROR|^$' "$OUT"
grep -q '^{"ok":true' "$OUT"; RC=$?
rm -f "$OUT"
exit $RC
