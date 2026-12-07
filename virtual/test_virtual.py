#!/usr/bin/env python3
import datetime
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

module_path = Path(__file__).with_name("alpcraft-virtual.py")
spec = importlib.util.spec_from_file_location("alpcraft_virtual", module_path)
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def fresh_request(port=25565):
    return json.dumps({"request": "open-java-port", "port": port, "protocol": "tcp", "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()})


class VirtualTests(unittest.TestCase):
    def test_memory_parser(self):
        self.assertEqual(cli.parse_memory("2G"), 2 * 1024**3)
        self.assertEqual(cli.parse_memory("512M"), 512 * 1024**2)
        with self.assertRaises(SystemExit):
            cli.parse_memory("2G; touch /tmp/pwned")

    def test_network_plan_is_read_only(self):
        args = cli.make_parser().parse_args(["network", "plan", "java"])
        out = io.StringIO()
        with redirect_stdout(out), patch.object(cli, "firewall_change") as firewall, patch("subprocess.run") as run:
            cli.network_action(args)
        self.assertIn("TCP 25565", out.getvalue())
        firewall.assert_not_called()
        run.assert_not_called()

    def test_public_network_change_requires_exact_confirmation(self):
        args = cli.make_parser().parse_args(["network", "open", "java", "--firewall"])
        with patch.object(cli, "has_non_loopback_game_binding", return_value=True), patch("builtins.input", return_value="NO"), patch.object(cli, "firewall_change") as firewall:
            with self.assertRaises(SystemExit):
                cli.network_action(args)
        firewall.assert_not_called()

    def test_bedrock_plan_uses_tcp_19132_without_modifying_host(self):
        args = cli.make_parser().parse_args(["network", "plan", "bedrock"])
        out = io.StringIO()
        with redirect_stdout(out), patch("subprocess.run") as run:
            cli.network_action(args)
        self.assertIn("TCP 19132", out.getvalue())
        run.assert_not_called()

    def test_bedrock_public_port_uses_current_nethernet_tcp_not_java_port(self):
        args = cli.make_parser().parse_args(["network", "open", "bedrock", "--firewall"])
        with patch.object(cli, "has_non_loopback_game_binding", return_value=True), patch("builtins.input", return_value="OPEN 19132/tcp"), patch.object(cli, "firewall_change", return_value=True) as firewall, redirect_stdout(io.StringIO()):
            cli.network_action(args)
        firewall.assert_called_once_with("open", 19132, "tcp")

    def test_bedrock_in_game_request_is_not_treated_as_java_approval(self):
        args = cli.make_parser().parse_args(["network", "pending", "bedrock"])
        out = io.StringIO()
        with redirect_stdout(out):
            cli.network_action(args)
        self.assertIn("TCP 19132", out.getvalue())
        self.assertNotIn("approve bedrock", out.getvalue())

    def test_non_loopback_bind_requires_explicit_opt_in(self):
        args = cli.make_parser().parse_args(["start", "--bind", "0.0.0.0"])
        with patch.object(cli, "ensure_eula_and_jar"), patch.object(cli.os, "getuid", return_value=1000), patch.object(cli, "build") as build:
            with self.assertRaises(SystemExit):
                cli.start(args)
        build.assert_not_called()

    def test_refuse_to_launch_container_as_root(self):
        args = cli.make_parser().parse_args(["start"])
        with patch.object(cli, "ensure_eula_and_jar"), patch.object(cli.os, "getuid", return_value=0), patch.object(cli, "build") as build:
            with self.assertRaises(SystemExit):
                cli.start(args)
        build.assert_not_called()

    def test_invalid_bind_rejected_before_build(self):
        args = cli.make_parser().parse_args(["start", "--bind", "example.com"])
        with patch.object(cli, "ensure_eula_and_jar"), patch.object(cli.os, "getuid", return_value=1000), patch.object(cli, "build") as build:
            with self.assertRaises(SystemExit):
                cli.start(args)
        build.assert_not_called()

    def test_approve_requires_non_loopback_container_binding(self):
        args = cli.make_parser().parse_args(["network", "approve", "java", "--firewall"])
        with tempfile.TemporaryDirectory() as temp, patch.object(cli, "REQUEST_FILE", Path(temp) / "request.json"), patch.object(cli, "has_non_loopback_game_binding", return_value=False), patch("builtins.input") as prompt, patch.object(cli, "firewall_change") as firewall:
            cli.REQUEST_FILE.write_text(fresh_request())
            with self.assertRaises(SystemExit):
                cli.network_action(args)
            prompt.assert_not_called()
            firewall.assert_not_called()
            self.assertTrue(cli.REQUEST_FILE.exists())

    def test_host_approval_applies_only_fixed_port_after_confirmation(self):
        args = cli.make_parser().parse_args(["network", "approve", "java", "--firewall"])
        with tempfile.TemporaryDirectory() as temp, patch.object(cli, "REQUEST_FILE", Path(temp) / "request.json"), patch.object(cli, "has_non_loopback_game_binding", return_value=True), patch("builtins.input", return_value="OPEN 25565/tcp"), patch.object(cli, "firewall_change", return_value=True) as firewall, redirect_stdout(io.StringIO()):
            cli.REQUEST_FILE.write_text(fresh_request())
            cli.network_action(args)
            firewall.assert_called_once_with("open", 25565, "tcp")
            self.assertFalse(cli.REQUEST_FILE.exists())

    def test_invalid_request_cannot_select_an_arbitrary_port(self):
        args = cli.make_parser().parse_args(["network", "approve", "java", "--firewall"])
        with tempfile.TemporaryDirectory() as temp, patch.object(cli, "REQUEST_FILE", Path(temp) / "request.json"), patch.object(cli, "has_non_loopback_game_binding", return_value=True), patch("builtins.input") as prompt:
            cli.REQUEST_FILE.write_text(fresh_request(port=22))
            with self.assertRaises(SystemExit):
                cli.network_action(args)
            prompt.assert_not_called()

    def test_stale_request_cannot_be_approved(self):
        args = cli.make_parser().parse_args(["network", "approve", "java", "--firewall"])
        old = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=16)).isoformat()
        with tempfile.TemporaryDirectory() as temp, patch.object(cli, "REQUEST_FILE", Path(temp) / "request.json"), patch.object(cli, "has_non_loopback_game_binding", return_value=True), patch("builtins.input") as prompt:
            cli.REQUEST_FILE.write_text(json.dumps({"request":"open-java-port","port":25565,"protocol":"tcp","created_utc":old}))
            with self.assertRaises(SystemExit):
                cli.network_action(args)
            prompt.assert_not_called()

    def test_automatic_close_refuses_to_delete_untracked_rules(self):
        args = cli.make_parser().parse_args(["network", "close", "java", "--firewall"])
        with patch.object(cli, "firewall_change") as firewall:
            with self.assertRaises(SystemExit):
                cli.network_action(args)
        firewall.assert_not_called()


if __name__ == "__main__":
    unittest.main()
