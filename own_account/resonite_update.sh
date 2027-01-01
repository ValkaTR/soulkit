#!/bin/bash
# His own copy of Resonite, kept fresh with steamcmd. Two folders, a and b: he runs from one, the new version is loaded into the other.
#   login    once, by hand: Steam asks for name, password and code. Only steamcmd sees them; it keeps a pass of its own
#   fetch    looks for a new public version and loads it beside the old one. Says "fresh", "ready" or what went wrong (then the exit code is not 0)
#   switch   from now on the loaded one (while Resonite is closed)
#   back     the one before again, and this version is never tried a second time
#   status
set -o pipefail
H=~/soulkit-own/resonite/app; C=~/soulkit-own/steamcmd; APP=2519830; export LC_ALL=C.UTF-8
mkdir -p $H $C/home; cd $H || exit 1
exec 9> $H/.lock; [ "$1" = status ] || flock -n 9 || { echo "busy"; exit 3; }
steam() { HOME=$C/home timeout $FRONT "${LIMIT:-1500}" nice -n 19 ionice -c3 $C/steamcmd.sh +@ShutdownOnFailedCommand 1 +@NoPromptForPassword "${ASK:-1}" "$@" +quit 9>&-; }
build() { cat "$1/.build" 2>/dev/null || echo 0; }
now() { readlink now; }
other() { [ "$(now)" = a ] && echo b || echo a; }
case $1 in
login)
  FRONT=--foreground   # else steamcmd may not read the keyboard, and stands still for ever
  read -rp "Steam account name: " name
  ASK=0 LIMIT=600 steam +login "$name" || { echo "Not logged in."; exit 1; }
  ASK=0 LIMIT=600 steam +login "$name" +app_license_request $APP
  (umask 077; echo "$name" > $C/account); echo "Done. Now: resonite_update.sh fetch" ;;
fetch)
  new=$(LIMIT=120 steam +login anonymous +app_info_update 1 +app_info_print $APP | awk '/"branches"/{b=1} b&&/"public"/{p=1} p&&/"buildid"/{gsub(/"/,"",$2); print $2; exit}')
  [[ $new =~ ^[0-9]+$ ]] || { echo "Steam does not tell its version"; exit 1; }
  [ "$(build now)" = "$new" ] && { echo fresh; exit 0; }
  grep -qx "$new" .bad 2>/dev/null && { echo "fresh (version $new did not work here)"; exit 0; }
  to=$(other); [ "$(build $to)" = "$new" ] && { echo ready; exit 0; }
  [ -f $C/account ] || { echo "login needed: ~/soulkitx/own_account/resonite_update.sh login"; exit 2; }
  [ "$(df --output=avail -BG $H | tail -1 | tr -dc 0-9)" -gt 8 ] || { echo "the disk is full"; exit 1; }
  rm -f $to/.build
  [ -d $to ] || cp -a --reflink=auto now/. $to/   # so that only the difference is loaded
  out=$(steam +@sSteamCmdForcePlatformType windows +force_install_dir $H/$to +login "$(cat $C/account)" +app_update $APP -beta public validate) || true
  grep -q "Success! App '$APP' fully installed" <<< "$out" || { echo "$out" | grep -i "error\|fail\|password\|logon" | tail -2; exit 1; }
  for d in Libraries rml_mods rml_libs rml_config; do mkdir -p $to/$d; cp -a now/$d/. $to/$d/; done
  sync; echo "$new" > $to/.build; echo ready ;;
switch)
  to=$(other); [ -f $to/.build ] || { echo "nothing loaded"; exit 1; }
  ln -sfn $to now.new && mv -T now.new now; echo "version $(cat now/Build.version)" ;;
back)
  build now >> .bad; to=$(other); [ -f $to/Resonite.exe ] || { echo "there is no other"; exit 1; }
  ln -sfn $to now.new && mv -T now.new now; echo "back to $(cat now/Build.version)" ;;
status)
  echo "runs $(cat now/Build.version 2>/dev/null) (build $(build now)), beside it $(cat $(other)/Build.version 2>/dev/null) (build $(build $(other)))"; [ -f $C/account ] && echo "logged in" || echo "login needed" ;;
*) sed -n 2,8p "$0" ;;
esac
