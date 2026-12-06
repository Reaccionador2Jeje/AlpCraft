#!/bin/sh
set -eu

fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || fail "Run as root (for example: su -)."
[ -r /etc/alpine-release ] || fail "This prototype currently supports Alpine Linux only."
command -v apk >/dev/null 2>&1 || fail "apk was not found; this does not look like Alpine Linux."

printf '%s\n' 'AlpCraft server setup (experimental)' \
  'This installs Java and configures a server from a JAR already on this machine.' \
  'It does not download Minecraft files or open network ports.'
if [ "${ALPCRAFT_SETUP_NONINTERACTIVE:-0}" = 1 ]; then
  jar_path=${ALPCRAFT_SERVER_JAR:-}
  max_ram=${ALPCRAFT_MAX_RAM:-2G}
  min_ram=${ALPCRAFT_MIN_RAM:-1G}
  eula_answer=${ALPCRAFT_EULA_ACCEPTED:-}
else
  printf '\nLocal path to your server JAR: '
  IFS= read -r jar_path
  printf 'Maximum heap memory [2G]: '
  IFS= read -r max_ram
  max_ram=${max_ram:-2G}
  printf 'Initial heap memory [1G]: '
  IFS= read -r min_ram
  min_ram=${min_ram:-1G}
  printf '\nThe server requires you to accept the Minecraft EULA. Read it at https://aka.ms/MinecraftEULA\n'
  printf 'If you agree, type YES to continue: '
  IFS= read -r eula_answer
fi
[ -n "$jar_path" ] || fail "A local server JAR path is required."
[ -f "$jar_path" ] && [ -r "$jar_path" ] || fail "Cannot read JAR file: $jar_path"

valid_memory() {
  printf '%s\n' "$1" | grep -Eq '^[0-9]+([Mm]|[Gg])$'
}
if ! valid_memory "$max_ram" || ! valid_memory "$min_ram"; then
  fail "Memory values must be a number followed by M or G, such as 1024M or 2G."
fi

script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
if [ -z "$script_dir" ]; then fail "Could not locate AlpCraft's service files."; fi

[ "$eula_answer" = YES ] || fail "EULA not accepted; no server files were installed."

apk add openjdk21-jre
if ! id -u alpcraft >/dev/null 2>&1; then
  addgroup -S alpcraft 2>/dev/null || true
  adduser -S -D -H -h /var/lib/alpcraft -s /sbin/nologin -G alpcraft alpcraft
fi
install -d -o alpcraft -g alpcraft -m 0750 /var/lib/alpcraft /var/log/alpcraft
install -o alpcraft -g alpcraft -m 0640 "$jar_path" /var/lib/alpcraft/server.jar
printf 'eula=true\n' > /var/lib/alpcraft/eula.txt
chown alpcraft:alpcraft /var/lib/alpcraft/eula.txt
chmod 0640 /var/lib/alpcraft/eula.txt

cat > /etc/conf.d/alpcraft <<EOF_CONFIG
SERVER_DIR="/var/lib/alpcraft"
SERVER_JAR="/var/lib/alpcraft/server.jar"
MIN_RAM="$min_ram"
MAX_RAM="$max_ram"
EOF_CONFIG
install -m 0755 "$script_dir/../openrc/alpcraft" /etc/init.d/alpcraft
install -m 0755 "$script_dir/alpcraft" /usr/local/bin/alpcraft
rc-update add alpcraft default
printf '\nSetup complete. Start the server with: rc-service alpcraft start\n'
printf 'Status: rc-service alpcraft status | Logs: /var/log/alpcraft/\n'
