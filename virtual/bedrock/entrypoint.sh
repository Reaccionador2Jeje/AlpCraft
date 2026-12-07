#!/bin/sh
set -eu
: "${BEDROCK_PORT:=19132}"
case "$BEDROCK_PORT" in *[!0-9]*|'') echo 'Invalid Bedrock UDP port' >&2; exit 2;; esac
[ "$BEDROCK_PORT" -ge 1 ] && [ "$BEDROCK_PORT" -le 65535 ] || { echo 'Invalid Bedrock UDP port' >&2; exit 2; }
[ -x /opt/bedrock/bedrock_server ] || { echo 'Bedrock Dedicated Server executable is missing. Stage the official Ubuntu Linux server package first.' >&2; exit 2; }
[ -r /data/server.properties ] || { echo 'Bedrock server.properties is missing; run alpcraft-bedrock.py init first.' >&2; exit 2; }
[ -r /data/alpcraft-eula-accepted.txt ] || { echo 'AlpCraft has no recorded EULA confirmation. Run init and explicitly accept the applicable terms first.' >&2; exit 2; }
cd /data
exec env LD_LIBRARY_PATH=/opt/bedrock:/opt/bedrock/lib /opt/bedrock/bedrock_server
