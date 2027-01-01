#!/usr/bin/env python3
"""Explicit local opt-in for the aggregate daily status; no token or test send."""

import argparse
import json
import os
import pathlib
import stat
import subprocess
import tempfile
from uuid import uuid4

CONTAINER = "trading-workspace-backend-1"
TARGET = "/var/lib/trading-workspace/xstu"
NAME = ".telegram-daily-status"
MODE = "daily_status"
LABEL = "Telegram-Tagesstatus"


def docker(*args):
    return subprocess.check_output(("docker", *args), text=True).strip()


def configured():
    return docker(
        "exec",
        CONTAINER,
        "python",
        "-c",
        "from app.core.config.settings import get_settings; "
        "t=get_settings().notification.telegram; "
        f"print('AKTIV' if t.{MODE}_opted_in else 'INAKTIV')",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scanner", action="store_true", help="Separater GD50-Aktienbericht"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--enable", action="store_true", help="Tagesstatus ausdrücklich aktivieren"
    )
    group.add_argument(
        "--disable", action="store_true", help="Datei-Freigabe zurückziehen"
    )
    args = parser.parse_args()
    global NAME, MODE, LABEL
    NAME, MODE, LABEL = (
        (".telegram-scanner-status", "scanner_status", "Telegram-Aktienbericht")
        if args.scanner
        else (".telegram-daily-status", "daily_status", "Telegram-Tagesstatus")
    )
    if not (args.enable or args.disable):
        print(LABEL, configured())
        return
    mounts = json.loads(docker("inspect", "--format", "{{json .Mounts}}", CONTAINER))
    matches = [
        m
        for m in mounts
        if m.get("Type") == "bind"
        and m.get("Destination") == TARGET
        and m.get("RW") is False
    ]
    if len(matches) != 1:
        raise RuntimeError(
            "Kein eindeutiger schreibgeschützter lokaler Marktdatenordner."
        )
    directory = pathlib.Path(matches[0]["Source"]).resolve(strict=True)
    expected = docker(
        "exec",
        CONTAINER,
        "python",
        "-c",
        "from app.core.config.settings import get_settings; "
        f"t=get_settings().notification.telegram; print(t.{MODE}_opt_in_file); "
        "print('TELEGRAM_CONFIGURED' if t.enabled and t.bot_token and t.chat_id "
        "else 'TELEGRAM_DISABLED')",
    ).splitlines()
    if len(expected) != 2 or expected[0] != f"{TARGET}/{NAME}":
        raise RuntimeError(
            "Installierter Tagesstatus unterstützt die erwartete Datei nicht."
        )
    if args.enable and expected[1] != "TELEGRAM_CONFIGURED":
        raise RuntimeError(
            "Bestehender Telegram-Zugang ist nicht aktiviert/konfiguriert."
        )
    uid = int(docker("exec", CONTAINER, "id", "-u"))
    gid = int(docker("exec", CONTAINER, "id", "-g"))
    dest = directory / NAME
    elevated = ["sudo"] if os.geteuid() != uid or os.getegid() != gid else []
    if dest.exists() or dest.is_symlink():
        info = dest.lstat()
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != uid
            or info.st_mode & 0o077
            or info.st_size > 16
        ):
            raise RuntimeError("Unerwartete Freigabedatei; keine Änderung.")
        if (
            subprocess.check_output([*elevated, "cat", "--", str(dest)]).strip()
            != b"enabled"
        ):
            raise RuntimeError("Unerwarteter Inhalt der Freigabedatei; keine Änderung.")
        if args.disable:
            subprocess.run([*elevated, "rm", "--", str(dest)], check=True)
    elif args.enable:
        inside_repo = subprocess.run(
            ["git", "-C", str(directory), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
        )
        staged = directory / (NAME + "." + uuid4().hex)
        if inside_repo.returncode == 0 and inside_repo.stdout.strip() == "true":
            for path in (dest, staged):
                if (
                    subprocess.run(
                        [
                            "git",
                            "-C",
                            str(directory),
                            "check-ignore",
                            "--quiet",
                            "--",
                            str(path),
                        ],
                        capture_output=True,
                    ).returncode
                    != 0
                ):
                    raise RuntimeError(
                        "Freigabedateien müssen außerhalb verfolgter Dateien liegen."
                    )
        with tempfile.TemporaryDirectory(prefix="tw-telegram-status-") as temp:
            source = pathlib.Path(temp) / "marker"
            source.write_text("enabled\n", encoding="utf-8")
            source.chmod(0o600)
            try:
                subprocess.run(
                    [
                        *elevated,
                        "install",
                        "-m",
                        "0600",
                        "-o",
                        str(uid),
                        "-g",
                        str(gid),
                        "--",
                        str(source),
                        str(staged),
                    ],
                    check=True,
                )
                # Atomically install without replacing an existing path.
                subprocess.run(
                    [*elevated, "ln", "-T", "--", str(staged), str(dest)], check=True
                )
            finally:
                if staged.exists():
                    subprocess.run(
                        [*elevated, "rm", "-f", "--", str(staged)], check=True
                    )
    status = configured()
    if status != ("AKTIV" if args.enable else "INAKTIV"):
        raise RuntimeError(
            "Freigabezustand weicht ab (Dateirechte oder Umgebungsvariable prüfen)."
        )
    print(LABEL, status, "(kein Testversand).")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as err:
        print("Konfiguration fehlgeschlagen:", type(err).__name__)
        raise SystemExit(1) from None
