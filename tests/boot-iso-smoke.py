#!/usr/bin/env python3
"""Boot an Alpine ISO in QEMU and verify its live userspace and OpenRC."""
import argparse
import re
import socket
import subprocess
import tempfile
import time
from pathlib import Path

ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("iso")
    parser.add_argument("--timeout", type=int, default=150)
    parser.add_argument("--log", default="/tmp/alpcraft-serial.log")
    args = parser.parse_args()

    iso = Path(args.iso).resolve()
    if not iso.is_file() or not iso.stat().st_size:
        raise SystemExit(f"ISO missing or empty: {iso}")

    output = bytearray()
    with tempfile.TemporaryDirectory(prefix="alpcraft-qemu-") as tmp:
        sock_path = str(Path(tmp) / "serial.sock")
        qemu = subprocess.Popen(
            [
                "qemu-system-x86_64", "-accel", "tcg", "-m", "2048",
                "-cdrom", str(iso), "-boot", "d", "-display", "none",
                "-monitor", "none", "-chardev",
                f"socket,id=serial,path={sock_path},server=on,wait=off",
                "-serial", "chardev:serial", "-no-reboot", "-no-shutdown",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        conn = None
        deadline = time.monotonic() + args.timeout
        try:
            while time.monotonic() < deadline:
                if qemu.poll() is not None:
                    raise RuntimeError(f"QEMU exited early with status {qemu.returncode}")
                try:
                    conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    conn.settimeout(0.5)
                    conn.connect(sock_path)
                    break
                except (FileNotFoundError, ConnectionRefusedError, TimeoutError):
                    if conn:
                        conn.close()
                    conn = None
                    time.sleep(0.2)
            if conn is None:
                raise RuntimeError("Timed out connecting to QEMU serial console")

            def receive_until(predicate, description: str, timeout: int = 60) -> None:
                end = min(deadline, time.monotonic() + timeout)
                while time.monotonic() < end:
                    if predicate(bytes(output)):
                        return
                    try:
                        chunk = conn.recv(4096)
                        if chunk:
                            output.extend(chunk)
                    except socket.timeout:
                        pass
                    if qemu.poll() is not None:
                        raise RuntimeError(f"QEMU exited while waiting for {description}")
                raise RuntimeError(f"Timed out waiting for {description}")

            receive_until(lambda b: b"login:" in b.lower(), "live login prompt")
            conn.sendall(b"root\r")
            # Alpine's install media allows a root login without a password.
            receive_until(
                lambda b: b"password:" in b.lower() or b.endswith(b"# "),
                "live root shell or password prompt",
                timeout=12,
            )
            if b"password:" in output.lower():
                conn.sendall(b"\r")
                receive_until(lambda b: b.endswith(b"# "), "live root shell", timeout=12)

            output.extend(b"\n__ALPCRAFT_SHELL_READY__\n")

            def run_check(command: bytes, marker: bytes, description: str) -> None:
                before = output.count(marker)
                conn.sendall(command + b"\r")
                receive_until(lambda b: b.count(marker) >= before + 2,
                              description, timeout=12)

            # Keep each command short and wait for the marker twice: once in the
            # shell's echoed input, then again in its actual command output.
            run_check(b"openssl version >/dev/null && echo OPENSSL_OK || echo OPENSSL_FAIL",
                      b"OPENSSL_OK", "OpenSSL check to execute")
            run_check(b"rc-status >/tmp/rc; echo RC_STATUS_OK",
                      b"RC_STATUS_OK", "OpenRC status command to execute")
            run_check(b"rc-service modloop status >/dev/null 2>&1 && echo MODLOOP_OK || echo MODLOOP_FAIL",
                      b"MODLOOP_OK", "modloop status command to execute")
            run_check(b"mount | grep -q /.modloop && echo MOUNT_OK || echo MOUNT_FAIL",
                      b"MOUNT_OK", "modloop mount check to execute")
            conn.sendall(b"cat /tmp/rc\r")
            receive_until(lambda b: b"Runlevel:" in b and b"default" in b,
                          "OpenRC default runlevel output", timeout=12)

            raw_text = output.decode("utf-8", errors="replace")
            Path(args.log).write_text(raw_text, encoding="utf-8")
            text = ANSI_RE.sub("", raw_text)
            required = {
                "live root shell is available": "__ALPCRAFT_SHELL_READY__",
                "OpenSSL is available for modloop verification": "OPENSSL_OK",
                "OpenRC rc-status command succeeded": "RC_STATUS_OK",
                "OpenRC reached the default runlevel": "Runlevel: default",
                "modloop OpenRC service is active": "MODLOOP_OK",
                "the kernel module squashfs is mounted": "MOUNT_OK",
            }
            missing = [description for description, marker in required.items()
                       if marker not in text]
            if missing:
                raise RuntimeError("Live system checks failed: " + "; ".join(missing))
            if "Missing openssl." in text:
                raise RuntimeError("Alpine disabled modloop signature verification: openssl is missing")
            print("Live ISO verification passed:")
            for description in required:
                print(f"- {description}")
            print(f"Serial transcript: {args.log}")
            return 0
        except Exception as exc:
            Path(args.log).write_text(output.decode("utf-8", errors="replace"),
                                      encoding="utf-8")
            raise SystemExit(f"{exc}\n--- QEMU serial output ({args.log}) ---\n"
                             f"{Path(args.log).read_text(encoding='utf-8', errors='replace')}")
        finally:
            if conn is not None:
                conn.close()
            if qemu.poll() is None:
                qemu.terminate()
                try:
                    qemu.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    qemu.kill()
                    qemu.wait()


if __name__ == "__main__":
    raise SystemExit(main())
