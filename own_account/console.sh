#!/bin/bash
# The real console of a character who lives on another computer: wakes him if he sleeps and opens his terminal, like ./start.sh does here.
# Ctrl+C closes only the window, he stays awake. To sleep: his button "Good night", or: console.sh sleep
#   console.sh                the console
#   console.sh sleep | wake | status | restart | update | reboot | poweroff | on | off | autostart on | autostart off
#   console.sh login          into Steam, once, for keeping his Resonite up to date
# Where he lives stands in console.env beside this file, see console.env.example.
. "$(dirname "$(readlink -f "$0")")/console.env" || exit 1
WAY=(-p "${SOULKIT_PORT:-22}" -o ConnectTimeout=8 -o ServerAliveInterval=10 -o ServerAliveCountMax=3); WHO=${SOULKIT_WHO:-shoroh_ru}
THERE=${SOULKIT_DIR:+cd $SOULKIT_DIR}; THERE=${THERE:-{ cd ~/soulkitx 2>/dev/null || cd ~/soulkit; \}}  # the older name, before 2027
case $1 in
  "") ;;
  help|-h|--help) sed -n '2,7s/^# \?//p' "$0"; exit;;
  login) exec ssh -t "${WAY[@]}" "$SOULKIT_AT" "$THERE && own_account/resonite_update.sh login";;  # the password goes only to Valve's steamcmd; it keeps a token, not the password
  reboot) read -rp "Really restart the whole computer? (yes) " b; [[ $b =~ ^(yes|y|да|д)$ ]] || exit;;&
  poweroff) read -rp "Really switch the whole computer off? (yes) " b; [[ $b =~ ^(yes|y|да|д)$ ]] || exit;;&
  *) exec ssh "${WAY[@]}" "$SOULKIT_AT" "$THERE && .venv/bin/python keeper.py $WHO $*";;
esac
# ./start.sh there wakes him if he sleeps and opens his terminal
ssh -t "${WAY[@]}" "$SOULKIT_AT" "$THERE && exec ./start.sh"
c=$?; [ $c = 255 ] && echo "No answer: the computer is off, restarting, or there is no network."
exit $c
