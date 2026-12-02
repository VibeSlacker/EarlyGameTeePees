#!/bin/bash
# Run Funcom's BuildMod (RunUAT.bat) under Proton in the Dev Kit prefix. One agent only: refuses if Unreal is running.
# Fixed 2026-11-30: watches the log for UAT's exit line, then kills the Wine session (umu used to hang forever after success).
# Usage: uat-run.sh <logname> [extra BuildMod args]   default args: -Cook -Pak -Compress
set -u
K=/mnt/moddrive/Epic/CEUE5Devkit
if pgrep -f '^[A-Z]:.*(UnrealEditor|UnrealPak|AutomationTool)' >/dev/null; then echo "REFUSED: Unreal/UAT already running in the prefix" >&2; exit 3; fi
NAME=$1; shift
ARGS=${*:--Cook -Pak -Compress}
LOGDIR=/mnt/moddrive/projects/EarlyGameTeePees/logs
export WINEPREFIX=/mnt/moddrive/prefixes/devkit GAMEID=umu-devkit
export PROTONPATH=$HOME/.local/share/Steam/compatibilitytools.d/GE-Proton11-11-x86_64 MESA_VK_DEVICE_SELECT='1002:67df!'
export DISPLAY=${DISPLAY:-:0} WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-wayland-1}
export XAUTHORITY=${XAUTHORITY:-$(tr '\0' '\n' < /proc/$(pgrep -x plasmashell | head -1)/environ | sed -n 's/^XAUTHORITY=//p')}
export PROTON_USE_XALIA=0
LOG="$LOGDIR/$NAME.log"
umu-run cmd /c "Z:$K/Engine/Build/BatchFiles/RunUAT.bat" BuildMod "-project=Z:$K/UE4/ConanSandbox.uproject" "-ScriptsForProject=Z:$K/UE4/ConanSandbox.uproject" -Mod=EarlyGameTeePees $ARGS -NoCompile -unattended > "$LOG" 2>&1 &
UMU=$!
# umu often never returns after UAT finishes (Wine session stays alive), so watch the log for UAT's exit line instead.
rc=""
while kill -0 $UMU 2>/dev/null; do
  rc=$(grep -aoP 'AutomationTool exiting with ExitCode=\K[0-9]+' "$LOG" | tail -1)
  [ -n "$rc" ] && break
  sleep 5
done
sleep 3; WINEPREFIX=$WINEPREFIX "$PROTONPATH/files/bin/wineserver" -k 2>/dev/null
wait $UMU; urc=$?
# no UAT exit line = umu/UAT died early (OOM kill, Wine failure): report umu's code, or 1
[ -z "$rc" ] && rc=$(grep -aoP 'AutomationTool exiting with ExitCode=\K[0-9]+' "$LOG" | tail -1)
[ -z "$rc" ] && { [ $urc -ne 0 ] && rc=$urc || rc=1; }
echo "exit=$rc log=$LOGDIR/$NAME.log"; exit $rc
