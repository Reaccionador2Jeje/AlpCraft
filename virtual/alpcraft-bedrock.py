#!/usr/bin/env python3
"""Run a user-supplied official Bedrock Dedicated Server in an Ubuntu container."""
from __future__ import annotations
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
BEDROCK = ROOT / "bedrock"
RUNTIME = BEDROCK / "runtime"
DATA = BEDROCK / "data"
IMAGE = "alpcraft-bedrock:local"
CONTAINER = "alpcraft-bedrock"
BDS_ZIP = "https://www.minecraft.net/en-us/download/server/bedrock"
PACKS_ROOT = ROOT.parent / "mod" / "bedrock-packs"


def fail(message: str, code: int = 2) -> None:
    print(f"Error: {message}", file=sys.stderr)
    raise SystemExit(code)


def engine() -> str:
    for name in ("docker", "podman"):
        found = shutil.which(name)
        if found:
            return found
    fail("Install Docker Engine/Desktop or Podman first. AlpCraft itself does not need to be installed.")


def run(command: list[str], *, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(command, check=check, text=True, capture_output=capture)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        fail(f"container command failed{': ' + detail if detail else ''}", exc.returncode or 1)


def parse_manifest(folder: Path) -> tuple[str, list[int]]:
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        return manifest["header"]["uuid"], manifest["header"]["version"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        fail(f"Invalid AlpCraft Bedrock pack manifest: {exc}")


def accepted_eula() -> None:
    print("Read the Minecraft EULA at https://aka.ms/MinecraftEULA and the Bedrock server terms on the official download page.")
    if input("If you agree, type YES to install/run Bedrock Dedicated Server: ").strip() != "YES":
        fail("EULA not accepted; Bedrock server was not staged.")


def init(args: argparse.Namespace) -> None:
    archive = Path(args.zip).expanduser().resolve()
    if not archive.is_file() or not os.access(archive, os.R_OK):
        fail(f"Cannot read official Bedrock server ZIP at {archive}")
    if RUNTIME.exists() and any(RUNTIME.iterdir()):
        fail(f"{RUNTIME} is not empty; refusing to overwrite the installed Bedrock server version.")
    if DATA.exists() and any(DATA.iterdir()):
        fail(f"{DATA} is not empty; refusing to overwrite existing Bedrock world/config data.")
    RUNTIME.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(archive) as zf, tempfile.TemporaryDirectory(prefix="bds-extract-", dir=BEDROCK) as scratch:
            infos = zf.infolist()
            total_size = sum(info.file_size for info in infos)
            if len(infos) > 50000 or total_size > 2 * 1024**3:
                fail("Server archive exceeds safe extraction limits (50,000 files or 2 GiB uncompressed).")
            corrupt_member = zf.testzip()
            if corrupt_member:
                fail(f"Server archive failed its ZIP CRC check at {corrupt_member}.")
            members = []
            has_binary = False
            for info in infos:
                name = info.filename
                path = PurePosixPath(name)
                mode = (info.external_attr >> 16) & 0o170000
                if path.is_absolute() or ".." in path.parts or mode == 0o120000:
                    fail(f"Unsafe path or symlink in server archive: {name}")
                if path.name == "bedrock_server":
                    has_binary = True
                members.append(info)
            if not has_binary:
                fail("ZIP does not contain the Bedrock Dedicated Server executable. Use the official Linux x86-64 archive.")
            accepted_eula()
            stage = Path(scratch)
            for info in members:
                zf.extract(info, stage)
            binary = next((p for p in stage.rglob("bedrock_server") if p.is_file()), None)
            if not binary:
                fail("Could not find the extracted bedrock_server executable.")
            for child in binary.parent.iterdir():
                destination = RUNTIME / child.name
                if child.is_dir():
                    shutil.copytree(child, destination)
                else:
                    shutil.copy2(child, destination)
    except zipfile.BadZipFile:
        fail("The supplied server archive is not a valid ZIP file.")
    binary = RUNTIME / "bedrock_server"
    if not binary.is_file():
        fail("The official ZIP must place bedrock_server and its shared libraries together in one directory.")
    binary.chmod(binary.stat().st_mode | 0o755)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "alpcraft-eula-accepted.txt").write_text("User explicitly typed YES after reviewing the Minecraft EULA and Bedrock server terms.\n", encoding="utf-8")
    props = DATA / "server.properties"
    if not props.exists():
        props.write_text("\n".join([
            "server-name=AlpCraft Bedrock",
            "gamemode=survival",
            "force-gamemode=false",
            "difficulty=easy",
            "allow-cheats=false",
            "max-players=10",
            "online-mode=true",
            "allow-list=true",
            "server-port=19132",
            "transport=nethernet",
            "enable-lan-visibility=true",
            "view-distance=16",
            "tick-distance=4",
            "level-name=AlpCraft",
            "default-player-permission-level=member",
            "texturepack-required=false",
            "",
        ]), encoding="utf-8")
    install_companion_packs()
    print(f"Bedrock server staged at {RUNTIME}; persistent world/config is under {DATA}.")
    print("EULA accepted interactively. Only the official ZIP you supplied was used; AlpCraft did not download a server binary.")


def install_companion_packs() -> None:
    if not (PACKS_ROOT / "AlpCraftCompanionBP" / "manifest.json").is_file():
        fail("AlpCraft Bedrock behavior pack sources are missing from this checkout.")
    behavior = DATA / "behavior_packs" / "AlpCraftCompanionBP"
    resources = DATA / "resource_packs" / "AlpCraftCompanionRP"
    if behavior.exists() or resources.exists():
        fail("AlpCraft companion pack folder already exists; refusing to overwrite it.")
    shutil.copytree(PACKS_ROOT / "AlpCraftCompanionBP", behavior)
    shutil.copytree(PACKS_ROOT / "AlpCraftCompanionRP", resources)
    bp_uuid, bp_version = parse_manifest(behavior)
    rp_uuid, rp_version = parse_manifest(resources)
    world = DATA / "worlds" / "AlpCraft"
    world.mkdir(parents=True, exist_ok=True)
    (world / "world_behavior_packs.json").write_text(json.dumps([{"pack_id": bp_uuid, "version": bp_version}], indent=2) + "\n", encoding="utf-8")
    (world / "world_resource_packs.json").write_text(json.dumps([{"pack_id": rp_uuid, "version": rp_version}], indent=2) + "\n", encoding="utf-8")
    print("Installed AlpCraft Companion Behavior/Resource Packs and activated them for the AlpCraft world.")


def published_ips() -> set[str]:
    result = run([engine(), "inspect", "--format", "{{json .HostConfig.PortBindings}}", CONTAINER], check=False, capture=True)
    if result.returncode:
        return set()
    try:
        bindings = json.loads(result.stdout)
        entries = bindings.get("19132/tcp") or []
        return {str(item.get("HostIp", "")) for item in entries if isinstance(item, dict)}
    except (json.JSONDecodeError, AttributeError):
        return set()


def start(args: argparse.Namespace) -> None:
    if not (RUNTIME / "bedrock_server").is_file() or not (DATA / "server.properties").is_file() or not (DATA / "alpcraft-eula-accepted.txt").is_file():
        fail(f"Bedrock is not initialized. Run: python3 virtual/alpcraft-bedrock.py init --zip /path/to/official-bedrock-server.zip")
    if hasattr(os, "getuid") and os.getuid() == 0:
        fail("Do not run the Minecraft server container as host root. Use a regular account with Docker/Podman access.")
    import ipaddress
    try:
        bind_ip = ipaddress.ip_address(args.bind)
    except ValueError:
        fail("Bind must be a numeric IPv4 address (default 127.0.0.1).")
    if bind_ip.version != 4:
        fail("This prototype supports IPv4 UDP port publishing only.")
    bind = str(bind_ip)
    if not bind_ip.is_loopback and not args.confirm_network_exposure:
        fail("Non-loopback binding exposes Bedrock UDP 19132. Re-run with --confirm-network-exposure only after reviewing network exposure.")
    cli = engine()
    existing = run([cli, "container", "inspect", CONTAINER], check=False, capture=True)
    if existing.returncode == 0:
        state = run([cli, "inspect", "--format", "{{.State.Running}}", CONTAINER], capture=True).stdout.strip()
        ips = published_ips()
        binding_matches = bind in ips or (bind == "0.0.0.0" and "" in ips)
        if not binding_matches and not args.recreate:
            fail(f"Existing Bedrock container uses host bind {sorted(ips)} rather than {bind}; stop it and retry --recreate to change exposure.")
        if state == "true":
            if args.recreate:
                fail("Container is running. Stop it deliberately before recreating; AlpCraft will not stop a live world automatically.")
            print("AlpCraft Bedrock is already running with its original binding.")
            return
        if not args.recreate:
            run([cli, "start", CONTAINER])
            print("Started existing Bedrock container with its original UDP port binding.")
            return
        if input("Type RECREATE alpcraft-bedrock to remove the stopped container (world data stays in virtual/bedrock/data): ").strip() != "RECREATE alpcraft-bedrock":
            fail("Container recreation not confirmed.")
        run([cli, "rm", CONTAINER])
    run([cli, "build", "--tag", IMAGE, str(BEDROCK)])
    uid = str(os.getuid()) if hasattr(os, "getuid") else "1000"
    gid = str(os.getgid()) if hasattr(os, "getgid") else "1000"
    run([cli, "run", "--detach", "--name", CONTAINER, "--restart", "unless-stopped",
         "--publish", f"{bind}:19132:19132/tcp", "--volume", f"{DATA}:/data",
         "--interactive", "--user", f"{uid}:{gid}", "--memory", args.memory, IMAGE])
    print(f"AlpCraft Bedrock started on {bind}:19132/udp. Host firewall/router were not changed.")


def stop(args: argparse.Namespace) -> None:
    result = run([engine(), "stop", CONTAINER], check=False, capture=True)
    print("AlpCraft Bedrock stopped; any router mapping/firewall rule remains unchanged." if result.returncode == 0 else "AlpCraft Bedrock is not running.")


def status(args: argparse.Namespace) -> None:
    result = run([engine(), "inspect", "--format", "{{.State.Status}} {{.NetworkSettings.Ports}}", CONTAINER], check=False, capture=True)
    print(result.stdout.strip() if result.returncode == 0 else "AlpCraft Bedrock is not created or is stopped.")


def logs(args: argparse.Namespace) -> None:
    run([engine(), "logs", "--tail", "100", "--follow", CONTAINER])


def console(args: argparse.Namespace) -> None:
    print("Attached to Bedrock Dedicated Server console. Detach safely with Ctrl-P then Ctrl-Q (do not stop the server).")
    run([engine(), "attach", "--sig-proxy=false", CONTAINER])


def main() -> None:
    parser = argparse.ArgumentParser(description="Portable Bedrock Dedicated Server runtime for AlpCraft (Ubuntu container; no AlpCraft distro install).")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("init", help="stage the official Bedrock Linux ZIP and install AlpCraft's add-on")
    p.add_argument("--zip", required=True, help=f"official Bedrock Dedicated Server Linux ZIP from {BDS_ZIP}")
    p.set_defaults(func=init)
    p = commands.add_parser("start", help="run Bedrock Dedicated Server in its separate Ubuntu container")
    p.add_argument("--bind", default="127.0.0.1")
    p.add_argument("--confirm-network-exposure", action="store_true")
    p.add_argument("--recreate", action="store_true")
    p.add_argument("--memory", default="4g", help="container memory limit, e.g. 4g")
    p.set_defaults(func=start)
    for name, func in (("stop", stop), ("status", status), ("logs", logs), ("console", console)):
        p = commands.add_parser(name)
        p.set_defaults(func=func)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
