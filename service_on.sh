#!/usr/bin/env bash
# The character lives as a service from now on: awake at once, and again after every start of the computer, also without any window.
# ./start.sh opens its console, Ctrl+C closes only that window. The opposite: ./service_off.sh
cd "$(dirname "$(readlink -f "$0")")" || exit 1
py=.venv/bin/python; [[ -x $py ]] || { echo "There is no .venv here yet: run ./setup.sh first."; exit 1; }
[[ -f service.py ]] || { echo "This engine does not know services yet: run ./update.sh first."; exit 1; }
if grep -q "^def switch" service.py; then exec $py -B service.py switch on; fi
$py -B service.py on && exec $py -B service.py start  # an engine from before this script
