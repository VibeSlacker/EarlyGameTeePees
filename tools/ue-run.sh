#!/bin/bash
# Run a headless Unreal commandlet in the Dev Kit prefix (one agent only: refuses if an editor is running).
# Usage: ue-run.sh <logname> <commandlet args...>    e.g. ue-run.sh import -run=pythonscript -script=Z:/path/x.py
set -u
K=/mnt/moddrive/Epic/CEUE5Devkit
# Match only real Wine processes (argv starts with a drive letter, e.g. S:\Epic\...\UnrealEditor.exe);
# a plain `pgrep -f UnrealEditor.exe` also matches whatever shell is running the check.
if pgrep -f '^[A-Z]:.*UnrealEditor' >/dev/null; then echo "REFUSED: an Unreal editor/commandlet is already running in the prefix" >&2; exit 3; fi
NAME=$1; shift
LOGDIR=/mnt/moddrive/projects/EarlyGameTeePees/logs; mkdir -p "$LOGDIR"
export WINEPREFIX=/mnt/moddrive/prefixes/devkit GAMEID=umu-devkit
export PROTONPATH=$HOME/.local/share/Steam/compatibilitytools.d/GE-Proton11-11-x86_64 MESA_VK_DEVICE_SELECT='1002:67df!'
export DISPLAY=${DISPLAY:-:0} WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-wayland-1}
export XAUTHORITY=${XAUTHORITY:-$(tr '\0' '\n' < /proc/$(pgrep -x plasmashell | head -1)/environ | sed -n 's/^XAUTHORITY=//p')}
# xalia (Proton's accessibility helper) outlives the commandlet and keeps the Wine session alive,
# which makes the NEXT run block forever in `wineserver -w`. Turn it off, and always kill the session after.
export PROTON_USE_XALIA=0
umu-run "$K/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "Z:$K/UE4/ConanSandbox.uproject" -ModDevKit "$@" \
  -unattended -nop4 -nosplash -NoSound -stdout -FullStdOutLogOutput > "$LOGDIR/$NAME.log" 2>&1 &
UMU=$!
# The editor process exits but umu-run can keep waiting; watch for the editor itself instead.
sleep 60
while pgrep -f '^[A-Z]:.*UnrealEditor-Cmd' >/dev/null; do sleep 5; done
sleep 5
WINEPREFIX=$WINEPREFIX "$PROTONPATH/files/bin/wineserver" -k 2>/dev/null
wait $UMU; rc=$?
grep -q "LogExit: Exiting" /mnt/moddrive/Epic/CEUE5Devkit/UE4/Saved/Logs/ConanSandbox.log && rc=0
echo "exit=$rc log=$LOGDIR/$NAME.log"
exit $rc
