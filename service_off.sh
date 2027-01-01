#!/usr/bin/env bash
# The character writes its diary and sleeps, and no longer wakes with the computer. Character, memory and settings stay.
# ./start.sh or ./service_on.sh wakes it again. To take the service away altogether: ./start.sh service remove
cd "$(dirname "$(readlink -f "$0")")" || exit 1
py=.venv/bin/python; [[ -x $py ]] || { echo "There is no .venv here yet: run ./setup.sh first."; exit 1; }
[[ -f service.py ]] || { echo "This engine does not know services yet: run ./update.sh first."; exit 1; }
if grep -q "^def switch" service.py; then exec $py -B service.py switch off; fi
$py -B service.py off && exec $py -B service.py stop  # an engine from before this script
