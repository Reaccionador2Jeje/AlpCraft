#!/usr/bin/env python3
"""Run an AlpCraft Java server in a portable Alpine container, without installing AlpCraft OS."""
from __future__ import annotations
import argparse
import datetime
import json
import ipaddress
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
IMAGE = "alpcraft-virtual:local"
CONTAINER = "alpcraft-virtual"
JAVA_PORT = 25565
REQUEST_FILE = DATA / "alpcraft-network-request.json"


def fail(message: str, code: int = 2) -> None:
    print(f"Error: {message}", file=sys.stderr)
    raise SystemExit(code)


def runtime() -> str:
    for candidate in ("docker", "podman"):
        found = shutil.which(candidate)
        if found:
            return found
    fail("Install Docker Engine/Desktop or Podman first. AlpCraft itself does not need to be installed.")


def run(args: list[str], *, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(args, check=check, text=True, capture_output=capture)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        fail(f"container command failed{': ' + detail if detail else ''}", exc.returncode or 1)


def init(args: argparse.Namespace) -> None:
    min_bytes, max_bytes = parse_memory(args.min_ram), parse_memory(args.max_ram)
    if min_bytes > max_bytes:
        fail("MIN_RAM cannot exceed MAX_RAM.")
    source = Path(args.jar).expanduser().resolve()
    if not source.is_file() or not os.access(source, os.R_OK):
        fail(f"Cannot read a server JAR at {source}")
    mod_source = Path(args.mod_jar).expanduser().resolve() if args.mod_jar else None
    if mod_source and (not mod_source.is_file() or not os.access(mod_source, os.R_OK)):
        fail(f"Cannot read AlpCraft Companion mod JAR at {mod_source}")
    if mod_source and mod_source == source:
        fail("Use different paths for the server launcher JAR and the Fabric mod JAR.")
    if DATA.exists() and any(DATA.iterdir()):
        fail(f"{DATA} is not empty; refusing to overwrite existing world/server data.")
    if args.accept_eula:
        accepted = input("Confirm that you read and agree to https://aka.ms/MinecraftEULA by typing YES: ").strip()
        if accepted != "YES":
            fail("EULA not accepted; no server files copied.")
    else:
        print("Read the Minecraft EULA at https://aka.ms/MinecraftEULA before continuing.")
        accepted = input("If you agree, type YES to accept and stage your local server JAR: ").strip()
        if accepted != "YES":
            fail("EULA not accepted; no server files copied.")
    DATA.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, DATA / "server.jar")
    if mod_source:
        mods_dir = DATA / "mods"
        mods_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(mod_source, mods_dir / "alpcraft-companion.jar")
        print("Staged AlpCraft Companion at data/mods/alpcraft-companion.jar; ensure the server launcher is a compatible Fabric server.")
    (DATA / "eula.txt").write_text("eula=true\n", encoding="ascii")
    (ROOT / "server-config.json").write_text(json.dumps({"min_ram": args.min_ram, "max_ram": args.max_ram}, indent=2) + "\n")
    print(f"Staged your local JAR and EULA choice in {DATA}. Nothing was downloaded from Minecraft.")


def parse_memory(value: str) -> int:
    import re
    match = re.fullmatch(r"([1-9][0-9]*)([MmGg])", value)
    if not match:
        fail("Memory must look like 1024M or 2G.")
    n = int(match.group(1))
    return n * (1024**3 if match.group(2).lower() == "g" else 1024**2)


def ensure_eula_and_jar() -> None:
    if not (DATA / "server.jar").is_file():
        fail(f"No server JAR staged. Run: alpcraft-virtual init --jar /path/to/your/server.jar")
    if not (DATA / "eula.txt").is_file() or (DATA / "eula.txt").read_text(encoding="ascii").strip() != "eula=true":
        fail("EULA is not accepted. Run init and explicitly agree first.")


def build(args: argparse.Namespace) -> str:
    engine = runtime()
    run([engine, "build", "--tag", IMAGE, str(ROOT)])
    return engine


def start(args: argparse.Namespace) -> None:
    ensure_eula_and_jar()
    if hasattr(os, "getuid") and os.getuid() == 0:
        fail("Do not run the Minecraft server container as host root. Use a regular account with access to Docker/Podman; membership in the Docker group still grants powerful host control.")
    try:
        bind_ip = ipaddress.ip_address(args.bind)
    except ValueError:
        fail("Bind must be a numeric IPv4 address (default 127.0.0.1).")
    if bind_ip.version != 4:
        fail("This prototype supports IPv4 port publishing only.")
    bind = str(bind_ip)
    if not bind_ip.is_loopback and not args.confirm_network_exposure:
        fail("Non-loopback binding exposes the game port to your network. Re-run with --confirm-network-exposure after reviewing your firewall/router setup.")
    min_bytes, max_bytes = parse_memory(args.min_ram), parse_memory(args.max_ram)
    if min_bytes > max_bytes:
        fail("MIN_RAM cannot exceed MAX_RAM.")
    engine = runtime()
    existing = run([engine, "container", "inspect", CONTAINER], check=False, capture=True)
    if existing.returncode == 0:
        state = run([engine, "inspect", "--format", "{{.State.Running}}", CONTAINER], capture=True).stdout.strip()
        existing_ips = container_host_ips(engine)
        binding_matches = bind in existing_ips or (bind == "0.0.0.0" and "" in existing_ips)
        if not binding_matches and not args.recreate:
            fail(f"Existing container uses host bind {sorted(existing_ips)} rather than {bind}. Stop it and retry with --recreate to change exposure; persistent data is kept.")
        if state == "true":
            if args.recreate:
                fail("The container is still running. Stop it deliberately first, then retry --recreate; no running world is stopped automatically.")
            print("AlpCraft Virtual is already running; existing port bindings were not changed. Use stop, then start --recreate to change the bind address.")
            return
        if not args.recreate:
            run([engine, "start", CONTAINER])
            print("Started existing AlpCraft Virtual container with its original port binding. Use stop, then start --recreate to change the bind address.")
            return
        if input("Type RECREATE alpcraft-virtual to remove the stopped container (world data remains in virtual/data): ").strip() != "RECREATE alpcraft-virtual":
            fail("Container recreation not confirmed; nothing changed.")
        run([engine, "rm", CONTAINER])
    engine = build(args)
    host_uid = str(os.getuid()) if hasattr(os, "getuid") else "1000"
    host_gid = str(os.getgid()) if hasattr(os, "getgid") else "1000"
    run([
        engine, "run", "--detach", "--name", CONTAINER, "--restart", "unless-stopped",
        "--publish", f"{bind}:{JAVA_PORT}:{JAVA_PORT}/tcp",
        "--volume", f"{DATA}:/data",
        "--user", f"{host_uid}:{host_gid}",
        "--memory", str(max_bytes + 1024**3),
        "--env", f"MIN_RAM={args.min_ram}", "--env", f"MAX_RAM={args.max_ram}", IMAGE,
    ])
    print(f"AlpCraft Virtual started on {bind}:{JAVA_PORT}/tcp. Default bind is loopback-only; router/firewall not changed.")


def status(args: argparse.Namespace) -> None:
    engine = runtime()
    result = run([engine, "inspect", "--format", "{{.State.Status}} {{.NetworkSettings.Ports}}", CONTAINER], check=False, capture=True)
    if result.returncode:
        print("AlpCraft Virtual is not created or is stopped.")
        return
    print(result.stdout.strip())


def stop(args: argparse.Namespace) -> None:
    engine = runtime()
    result = run([engine, "stop", CONTAINER], check=False, capture=True)
    if result.returncode:
        print("AlpCraft Virtual is not running.")
    else:
        print("AlpCraft Virtual stopped. Any router mapping or firewall rule is left unchanged; close it separately if enabled.")


def logs(args: argparse.Namespace) -> None:
    engine = runtime()
    run([engine, "logs", "--tail", "100", "--follow", CONTAINER])


def network_plan(args: argparse.Namespace) -> None:
    print("Network plan — Java server only (Bedrock Dedicated Server is not hosted by this runtime yet)")
    print("Game port: TCP 25565; private default bind: 127.0.0.1 (local computer only)")
    print("For LAN play, bind the server to an intentional LAN address; for internet play, you also need a router mapping and host firewall rule.")
    print("No network setting is changed by this plan command.")


def lan_ip() -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("192.0.2.1", 9))
        addr = sock.getsockname()[0]
        sock.close()
        return addr
    except OSError:
        fail("Could not determine a LAN IPv4 address. Run from the server host and check its network connection.")


def firewall_change(action: str, port: int, protocol: str) -> bool:
    privilege = []
    if hasattr(os, "geteuid") and os.geteuid() != 0:
        sudo = shutil.which("sudo")
        if sudo:
            privilege = [sudo]
    ufw = shutil.which("ufw")
    if ufw:
        state = run(privilege + [ufw, "status"], check=False, capture=True).stdout.lower()
        if "status: active" not in state:
            print("UFW is installed but not active; no UFW rule changed.")
            return False
        cmd = [ufw, "allow" if action == "open" else "delete", f"{port}/{protocol}"]
        print("Firewall change:", " ".join(cmd))
        run(privilege + cmd)
        return True
    fw = shutil.which("firewall-cmd")
    if fw:
        state = run(privilege + [fw, "--state"], check=False, capture=True).stdout.strip()
        if state != "running":
            print("firewalld is installed but not running; no rule changed.")
            return False
        flag = "--add-port" if action == "open" else "--remove-port"
        run(privilege + [fw, "--permanent", f"{flag}={port}/{protocol}"])
        run(privilege + [fw, "--reload"])
        return True
    print("No supported active host firewall (ufw/firewalld) detected; no firewall rule changed.")
    return False


def container_host_ips(engine: str) -> set[str]:
    result = run([engine, "inspect", "--format", "{{json .HostConfig.PortBindings}}", CONTAINER], check=False, capture=True)
    if result.returncode:
        return set()
    try:
        bindings = json.loads(result.stdout)
        entries = bindings.get("25565/tcp") or []
        return {str(item.get("HostIp", "")) for item in entries if isinstance(item, dict)}
    except (json.JSONDecodeError, AttributeError):
        return set()


def has_non_loopback_game_binding() -> bool:
    engine = runtime()
    state = run([engine, "inspect", "--format", "{{.State.Running}}", CONTAINER], check=False, capture=True)
    if state.returncode or state.stdout.strip() != "true":
        return False
    for host_ip in container_host_ips(engine):
        if host_ip in ("", "0.0.0.0"):
            return True
        try:
            if not ipaddress.ip_address(host_ip).is_loopback:
                return True
        except ValueError:
            continue
    return False


def network_apply(args: argparse.Namespace) -> None:
    profile = args.profile
    if args.action == "plan":
        if profile == "bedrock":
            fail("Bedrock Dedicated Server is a separate runtime and is not managed by AlpCraft Virtual yet.")
        network_plan(args)
        return
    if args.action == "pending":
        if not REQUEST_FILE.is_file():
            print("No pending in-game host network request.")
            return
        try:
            request = json.loads(REQUEST_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            fail("Pending request file is unreadable/invalid. Refusing to act on it.")
        if not isinstance(request, dict) or request.get("request") != "open-java-port" or request.get("port") != JAVA_PORT or request.get("protocol") != "tcp" or not isinstance(request.get("created_utc"), str):
            fail("Pending request is not the expected fixed Java TCP 25565 request. Refusing to act.")
        print(f"Pending request: open Java TCP 25565 (created {request['created_utc']}). No changes applied.")
        print("Review it and, if you approve, use: network approve java --firewall --router-upnp")
        return
    if profile != "java":
        fail("Only the Java profile is supported by the current virtual runtime. Bedrock needs its own server runtime.")
    port, protocol = JAVA_PORT, "tcp"
    approved_request = args.action == "approve"
    action = "open" if approved_request else args.action
    if action == "close":
        fail("Automatic close is disabled so AlpCraft cannot remove a firewall/router rule you created elsewhere. Remove only the specific AlpCraft rule/mapping in your host firewall/router UI; UPnP leases created by AlpCraft expire after one hour.")
    if action == "open" and not has_non_loopback_game_binding():
        fail("The Java server container must be running with a non-loopback TCP 25565 host binding before opening firewall/router access.")
    if approved_request:
        if not REQUEST_FILE.is_file():
            fail("No pending in-game host network request to approve.")
        try:
            request = json.loads(REQUEST_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            fail("Pending request file is unreadable/invalid. Refusing to act on it.")
        if not isinstance(request, dict) or request.get("request") != "open-java-port" or request.get("port") != JAVA_PORT or request.get("protocol") != "tcp":
            fail("Pending request is not the expected fixed Java TCP 25565 request. Refusing to act on it.")
        try:
            created = datetime.datetime.fromisoformat(request["created_utc"].replace("Z", "+00:00"))
            age = datetime.datetime.now(datetime.timezone.utc) - created.astimezone(datetime.timezone.utc)
        except (KeyError, TypeError, ValueError):
            fail("Pending request timestamp is invalid. Refusing to act on it.")
        if age < datetime.timedelta(0) or age > datetime.timedelta(minutes=15):
            fail("Pending request is older than 15 minutes or has a future timestamp. Ask the operator to create a fresh request.")
        if not args.firewall and not args.router_upnp:
            fail("Choose --firewall and/or --router-upnp; approval without a selected action changes nothing.")
    if not args.firewall and not args.router_upnp:
        fail("No host/router target selected. Choose --firewall and/or --router-upnp; nothing changed.")
    print(f"Requested action: {action} {profile} host port {port}/{protocol}.")
    print("This changes reachability of the Minecraft server. Only do this on a host and router you administer.")
    upnpc = shutil.which("upnpc") if args.router_upnp else None
    if args.router_upnp and not upnpc:
        fail("UPnP was requested but miniupnpc's upnpc command is not installed; router not changed.")
    if args.firewall:
        expected = f"{action.upper()} {port}/{protocol}"
        if input(f"Type {expected} to change the active host firewall rule: ").strip() != expected:
            fail("Firewall action not confirmed; nothing changed.")
    if args.router_upnp:
        expected = f"{action.upper()} ROUTER {port}/{protocol}"
        if input(f"Type {expected} to change the router via UPnP: ").strip() != expected:
            fail("Router action not confirmed; no UPnP request sent.")
    router_changed = False
    if args.router_upnp:
        run([upnpc, "-a", lan_ip(), str(port), str(port), protocol.upper(), "3600"])
        router_changed = True
    if args.firewall:
        try:
            firewall_applied = firewall_change(action, port, protocol)
        except SystemExit:
            if router_changed and action == "open":
                run([upnpc, "-d", str(port), protocol.upper()], check=False)
                print("Firewall step failed; attempted to roll back the UPnP mapping.", file=sys.stderr)
            raise
        if not firewall_applied:
            if router_changed and action == "open":
                run([upnpc, "-d", str(port), protocol.upper()], check=False)
                print("No supported active firewall was changed; attempted to roll back the UPnP mapping.", file=sys.stderr)
            fail("Host firewall action was not applied; request remains pending for review.")
    if approved_request:
        REQUEST_FILE.unlink(missing_ok=True)
        print("Approved in-game request processed and removed from the shared server data folder.")
    if action == "open":
        print("Requested rules applied where supported. Verify router/firewall status independently; this does not prove the port is reachable from the internet.")
    else:
        print("Requested rules removed where supported. Verify any manually-created router/firewall rules separately.")


def network_pending(args: argparse.Namespace) -> None:
    if not REQUEST_FILE.is_file():
        print("No pending in-game host network request.")
        return
    try:
        request = json.loads(REQUEST_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        fail("Pending request file is unreadable/invalid. Refusing to act on it.")
    if not isinstance(request, dict) or request.get("request") != "open-java-port" or request.get("port") != JAVA_PORT or request.get("protocol") != "tcp":
        fail("Pending request is not the expected fixed Java TCP 25565 request. Refusing to act on it.")
    print(f"Pending request: open Java TCP 25565 (created {request.get('created_utc', 'unknown')}). No changes applied.")
    print("Review it and, if you approve, use: alpcraft-virtual network approve java --firewall --router-upnp")


def network_action(args: argparse.Namespace) -> None:
    if args.action == "pending":
        network_pending(args)
    else:
        network_apply(args)




def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the AlpCraft Java server in an Alpine container without installing AlpCraft OS.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init", help="stage a local server JAR after explicit EULA acceptance")
    p.add_argument("--jar", required=True, help="path to a server JAR you already have (use a Fabric server launcher when installing the mod)")
    p.add_argument("--mod-jar", help="optional AlpCraft Companion Fabric mod JAR to stage under data/mods/")
    p.add_argument("--min-ram", default="1G")
    p.add_argument("--max-ram", default="2G")
    p.add_argument("--accept-eula", action="store_true", help="still requires typing YES interactively")
    p.set_defaults(func=init)
    p = sub.add_parser("start", help="build and run the portable Alpine container")
    p.add_argument("--bind", default="127.0.0.1", help="numeric host IP; defaults to loopback only")
    p.add_argument("--confirm-network-exposure", action="store_true")
    p.add_argument("--recreate", action="store_true", help="after stopping, recreate the container with changed port bindings; persistent data is retained")
    p.add_argument("--min-ram", default="1G")
    p.add_argument("--max-ram", default="2G")
    p.set_defaults(func=start)
    for name, func in (("status", status), ("stop", stop), ("logs", logs)):
        p = sub.add_parser(name)
        p.set_defaults(func=func)
    p = sub.add_parser("network", help="safely plan or apply Java port rules")
    p.add_argument("action", choices=("plan", "pending", "approve", "open", "close"))
    p.add_argument("profile", choices=("java", "bedrock"))
    p.add_argument("--firewall", action="store_true", help="explicitly request a host firewall change")
    p.add_argument("--router-upnp", action="store_true", help="explicitly request router mapping through UPnP")
    p.set_defaults(func=network_action)
    return parser


if __name__ == "__main__":
    args = make_parser().parse_args()
    args.func(args)
