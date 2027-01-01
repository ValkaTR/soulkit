#!/usr/bin/env bash
# From now on the character wakes with the computer. Sets the service up first, if there is none yet. Starts nothing now: that is ./start.sh
cd "$(dirname "$(readlink -f "$0")")" || exit 1
py=.venv/bin/python; [[ -x $py ]] || { echo "There is no .venv here yet: run ./setup.sh first."; exit 1; }
grep -q "^def awake" service.py 2>/dev/null || { echo "This engine is older than this script: run ./update.sh first."; exit 1; }
exec $py -B service.py switch on
