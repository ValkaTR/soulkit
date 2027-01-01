#!/usr/bin/env bash
# Brings the newest engine (the program) from GitHub, without losing anything of yours: characters, memory and settings stay.
#   ./update.sh          update, if there is something new
#   ./update.sh look     only look: which version this is, and what is new
# If the character lives as a service, it writes its diary, sleeps while the files are exchanged, and wakes up again.
# Which versions come, the stable ones or everything new: .venv/bin/python renew.py branch stable | latest
cd "$(dirname "$(readlink -f "$0")")" || exit 1
py=.venv/bin/python; [[ -x $py ]] || { echo "There is no .venv here yet: run ./setup.sh first."; exit 1; }
case $1 in
  "") ;;
  look) exec $py -B renew.py;;
  *) sed -n '2,6s/^# \?//p' "$0"; exit 1;;
esac
if grep -q "^def update" service.py 2>/dev/null; then exec $py -B service.py update; fi
# an engine from before this script: nobody may be awake in it
exec 9>.lock; flock -n 9 || { echo "The character is awake. Say good night first, or ask it: «update the engine»."; exit 1; }
flock -u 9; exec $py -B renew.py now
