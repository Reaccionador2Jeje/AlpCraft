#!/usr/bin/env python3
"""Sanity-check the Bedrock companion pack JSON and package contents."""
import json
from pathlib import Path
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
packs = root / "bedrock-packs"
bp = packs / "AlpCraftCompanionBP"
rp = packs / "AlpCraftCompanionRP"
expected_blocks = {"command_console", "private_anchor", "public_beacon"}

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

bp_manifest = load(bp / "manifest.json")
rp_manifest = load(rp / "manifest.json")
assert bp_manifest["header"]["min_engine_version"] >= [1, 21, 80]
assert rp_manifest["header"]["min_engine_version"] >= [1, 21, 80]
assert bp_manifest["dependencies"][0]["uuid"] == rp_manifest["header"]["uuid"]
assert bp_manifest["dependencies"][1]["module_name"] == "@minecraft/server"
assert bp_manifest["dependencies"][1]["version"] == "2.0.0"

for name in expected_blocks:
    data = load(bp / "blocks" / f"{name}.json")["minecraft:block"]
    assert data["description"]["identifier"] == f"alpcraft:{name}"
    assert data["description"]["menu_category"]["category"] == "construction"
    assert f"alpcraft:{name}" in data["components"]
    assert (rp / "textures" / "blocks" / f"{name}.png").is_file()

for path in packs.rglob("*.json"):
    load(path)

addon = root / "build" / "alpcraft-companion-bedrock.mcaddon"
assert addon.is_file()
with ZipFile(addon) as archive:
    names = set(archive.namelist())
    assert "AlpCraftCompanionBP/manifest.json" in names
    assert "AlpCraftCompanionRP/manifest.json" in names
    for name in expected_blocks:
        assert f"AlpCraftCompanionBP/blocks/{name}.json" in names
print("Bedrock packs: manifests, blocks, creative categories, textures, and .mcaddon package validated.")
