#!/usr/bin/env bash
# Switches the character off: it writes its diary first. ./start.sh wakes it again.
# Whether it wakes with the computer stays as it is: see ./service_autostart_on.sh and ./service_autostart_off.sh
cd "$(dirname "$(readlink -f "$0")")" || exit 1
py=.venv/bin/python; [[ -x $py ]] || { echo "There is no .venv here yet: run ./setup.sh first."; exit 1; }
grep -q "^def awake" service.py 2>/dev/null || { echo "This engine is older than this script: run ./update.sh first."; exit 1; }
exec $py -B service.py end
