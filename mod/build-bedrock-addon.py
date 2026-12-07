#!/usr/bin/env python3
"""Package the Bedrock behavior/resource packs as an importable .mcaddon."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
packs = root / "bedrock-packs"
out = root / "build" / "alpcraft-companion-bedrock.mcaddon"
out.parent.mkdir(parents=True, exist_ok=True)
with ZipFile(out, "w", ZIP_DEFLATED) as archive:
    for pack in ("AlpCraftCompanionBP", "AlpCraftCompanionRP"):
        for path in sorted((packs / pack).rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(packs))
print(out)
