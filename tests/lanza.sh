#!/bin/bash
# Lanza los tests, de cuatro en cuatro: tests/lanza.sh [Orange|Orange-Gualbe] [nombres…]
cd "$(dirname "$0")/.." || exit 1
export PYTHONNOUSERSITE=1 QT_QPA_PLATFORM=offscreen
if [ "$1" = --uno ]; then
  log=$(mktemp); t=$SECONDS
  "/Applications/$2.app/Contents/MacOS/python" "tests/test_$3.py" >"$log" 2>&1; mal=$?
  if [ $mal = 0 ]; then echo "✔ $3 ($((SECONDS-t)) s) $(tail -1 "$log")"
  else echo "✘ $3 ($((SECONDS-t)) s)"; grep -v "^OK\|  ✔" "$log" | tail -25; fi
  rm -f "$log"; exit $mal
fi
app="${1:-Orange}"; shift
[ $# = 0 ] && set -- $(ls tests/test_*.py | sed 's:tests/test_::; s:\.py$::')
printf '%s\n' "$@" | xargs -P 4 -n 1 tests/lanza.sh --uno "$app"
