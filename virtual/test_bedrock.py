#!/usr/bin/env python3
import importlib.util
import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

module_path = Path(__file__).with_name("alpcraft-bedrock.py")
spec = importlib.util.spec_from_file_location("alpcraft_bedrock", module_path)
bds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bds)


class BedrockTests(unittest.TestCase):
    def test_init_stages_binary_and_auto_installs_companion_with_eula(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "bds.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("bedrock-server/bedrock_server", "#!/bin/sh\nexit 0\n")
                zf.writestr("bedrock-server/server.properties", "server-name=test\n")
                zf.writestr("bedrock-server/libbedrock.so", "fake")
            with patch.object(bds, "BEDROCK", root / "bedrock"), patch.object(bds, "RUNTIME", root / "bedrock/runtime"), patch.object(bds, "DATA", root / "bedrock/data"), patch("builtins.input", return_value="YES"):
                bds.init(type("Args", (), {"zip": str(archive)})())
                self.assertTrue((root / "bedrock/runtime/bedrock_server").stat().st_mode & 0o111)
                props = (root / "bedrock/data/server.properties").read_text()
                self.assertIn("transport=nethernet", props)
                self.assertIn("allow-list=true", props)
                self.assertNotIn("eula=true", props)
                self.assertTrue((root / "bedrock/data/alpcraft-eula-accepted.txt").is_file())
                self.assertTrue((root / "bedrock/data/behavior_packs/AlpCraftCompanionBP/manifest.json").is_file())
                self.assertTrue((root / "bedrock/data/resource_packs/AlpCraftCompanionRP/manifest.json").is_file())
                active = json.loads((root / "bedrock/data/worlds/AlpCraft/world_behavior_packs.json").read_text())
                self.assertEqual(active[0]["pack_id"], "569e4bd9-8e92-4576-8df3-6f954dc7ba79")

    def test_refuses_zip_path_traversal_before_acceptance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "unsafe.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("bedrock_server", "binary")
                zf.writestr("../../outside.txt", "bad")
            with patch.object(bds, "BEDROCK", root / "bedrock"), patch.object(bds, "RUNTIME", root / "bedrock/runtime"), patch.object(bds, "DATA", root / "bedrock/data"), patch("builtins.input") as prompt:
                with self.assertRaises(SystemExit):
                    bds.init(type("Args", (), {"zip": str(archive)})())
                prompt.assert_not_called()
                self.assertFalse((root / "outside.txt").exists())

    def test_requires_explicit_eula_consent(self):
        with patch("builtins.input", return_value="NO"):
            with self.assertRaises(SystemExit):
                bds.accepted_eula()


if __name__ == "__main__":
    unittest.main()
