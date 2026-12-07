#!/bin/sh
set -eu
: "${MIN_RAM:=1G}"
: "${MAX_RAM:=2G}"

printf '%s\n' "$MIN_RAM" | grep -Eq '^[1-9][0-9]*([Mm]|[Gg])$' || { echo 'Invalid MIN_RAM' >&2; exit 2; }
printf '%s\n' "$MAX_RAM" | grep -Eq '^[1-9][0-9]*([Mm]|[Gg])$' || { echo 'Invalid MAX_RAM' >&2; exit 2; }
[ -r /data/server.jar ] || { echo 'Place your licensed server.jar in the persistent data directory first.' >&2; exit 2; }
[ -r /data/eula.txt ] && grep -qx 'eula=true' /data/eula.txt || {
  echo 'EULA not accepted. Use the host launcher init --accept-eula only after reading and agreeing to it.' >&2
  exit 2
}
exec java "-Xms${MIN_RAM}" "-Xmx${MAX_RAM}" -jar /data/server.jar nogui
