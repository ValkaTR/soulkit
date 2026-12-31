#!/bin/bash
# His own Resonite, started without Steam, so that you can play with your Steam account on another computer at the same time.
# Everything of his (login, settings, cache) lives in ~/soulkit-own/resonite and never mixes with the Steam copy's.
# resonite.sh sound: only his microphone, which must be there before his voice.
S=~/.local/share/Steam; C=$S/steamapps/common; H=~/soulkit-own/resonite
R=$(readlink -f $H/app/now); [ -f "$R/Resonite.exe" ] || R=$C/Resonite  # his own copy, see resonite_update.sh; else the one of Steam
# his microphone: a silent device of his own, or he would hear and repeat the loudspeakers
for i in $(seq 30); do pactl info >/dev/null 2>&1 && break; sleep 1; done
pactl list short sinks | grep -q soulkit_voice || pactl load-module module-null-sink sink_name=soulkit_voice sink_properties=device.description=Soulkit_voice >/dev/null
pactl list short sources | grep -q soulkit_mic || pactl load-module module-remap-source master=soulkit_voice.monitor source_name=soulkit_mic source_properties=device.description=Soulkit_microphone >/dev/null
sleep 1; pactl set-default-source soulkit_mic
[ "$1" = sound ] && exit 0
if pgrep -x steam >/dev/null; then echo "Steam is still running here. Close it first: Steam > Exit."; exit 1; fi
if pgrep -f "^[^ ]*dotnet Renderite" >/dev/null; then echo "Resonite is already running."; exit 1; fi
mkdir -p $H/{proton,data,cache,logs}
find $H/logs -name "*.log" -mtime +14 -delete
export DISPLAY=${DISPLAY:-:0} HOST_LC_ALL=ru_RU.UTF-8
export DXVK_FRAME_RATE=30  # nobody looks at this screen: fewer pictures, a cooler computer
export STEAM_COMPAT_CLIENT_INSTALL_PATH=$S STEAM_COMPAT_DATA_PATH=$H/proton STEAM_COMPAT_INSTALL_PATH=$R STEAM_COMPAT_LIBRARY_PATHS=$S/steamapps
cd "$R" || exit 1
exec "$C/SteamLinuxRuntime_sniper/_v2-entry-point" --verb=waitforexitandrun -- "$C/Proton 10.0/proton" waitforexitandrun "$R/Resonite.exe" -Screen -DataPath $H/data -CachePath $H/cache -LogsPath $H/logs "$@"
