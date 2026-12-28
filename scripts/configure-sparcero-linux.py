#!/usr/bin/env python3
"""Opt in using the existing read-only market-data bind; no Compose/seal changes."""

import getpass
import json
import os
import pathlib
import stat
import subprocess
import tempfile
from uuid import uuid4

CONTAINER = "trading-workspace-backend-1"
TARGET = "/var/lib/trading-workspace/xstu"
NAME = ".sparcero-api-key"


def docker(*args):
    return subprocess.check_output(("docker", *args), text=True).strip()


def main():
    mounts = json.loads(docker("inspect", "--format", "{{json .Mounts}}", CONTAINER))
    matches = [
        m
        for m in mounts
        if m.get("Type") == "bind" and m.get("Destination") == TARGET and m.get("RW") is False
    ]
    if len(matches) != 1:
        raise RuntimeError("Kein eindeutiger schreibgeschützter lokaler Marktdatenordner.")
    directory = pathlib.Path(matches[0]["Source"]).resolve(strict=True)
    if not directory.is_dir():
        raise RuntimeError("Marktdatenordner nicht verfügbar.")
    # Check installed code before writing: an older release cannot use the file.
    expected = docker(
        "exec",
        CONTAINER,
        "python",
        "-c",
        "from app.core.config.settings import get_settings; print(get_settings().market_data.sparcero.key_file)",
    )
    if expected != f"{TARGET}/{NAME}":
        raise RuntimeError("Sparcero-fähiges Release ist noch nicht installiert.")
    uid = int(docker("exec", CONTAINER, "id", "-u"))
    gid = int(docker("exec", CONTAINER, "id", "-g"))
    dest = directory / NAME
    inside_repo = subprocess.run(
        ["git", "-C", str(directory), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
    )
    if inside_repo.returncode == 0 and inside_repo.stdout.strip() == "true":
        ignored = subprocess.run(
            ["git", "-C", str(directory), "check-ignore", "--quiet", "--", str(dest)],
            capture_output=True,
        )
        if ignored.returncode != 0:
            raise RuntimeError("Ein Schlüssel im Git-Arbeitsbaum muss ignoriert sein.")
    if dest.exists() or dest.is_symlink():
        # Never overwrite an unexpected file or rotate a working key silently.
        if dest.is_symlink() or not stat.S_ISREG(dest.stat().st_mode):
            raise RuntimeError("Unerwartete Schlüsseldatei; keine Änderung.")
        rotate = input("Vorhandenen Sparcero-Schlüssel ersetzen? [ja/NEIN] ").strip().lower()
        if rotate != "ja":
            print("Unverändert.")
            return
    key = getpass.getpass("Kostenloser Sparcero-API-Schlüssel: ").strip()
    if not key or len(key) > 1024 or any(c.isspace() for c in key):
        raise RuntimeError("Ungültiger Schlüsselwert; keine Änderung.")
    # Temporary input is private; only the backend's runtime UID can read the
    # installed credential. sudo is needed only if Linux UIDs differ.
    with tempfile.TemporaryDirectory(prefix="tw-sparcero-") as temp:
        source = pathlib.Path(temp) / "key"
        source.write_text(key + "\n", encoding="utf-8")
        source.chmod(0o600)
        elevated = ["sudo"] if os.geteuid() != uid or os.getegid() != gid else []
        staged = directory / (NAME + "." + uuid4().hex)
        if inside_repo.returncode == 0 and inside_repo.stdout.strip() == "true":
            ignored = subprocess.run(
                ["git", "-C", str(directory), "check-ignore", "--quiet", "--", str(staged)],
                capture_output=True,
            )
            if ignored.returncode != 0:
                raise RuntimeError(
                    "Auch die temporäre Schlüsseldatei muss außerhalb verfolgter Dateien liegen."
                )
        try:
            subprocess.run(
                elevated
                + [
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
            subprocess.run(elevated + ["mv", "-T", "--", str(staged), str(dest)], check=True)
        finally:
            if staged.exists():
                subprocess.run(elevated + ["rm", "-f", "--", str(staged)], check=True)
    status = docker(
        "exec",
        CONTAINER,
        "python",
        "-c",
        "from app.core.config.settings import get_settings; print('OK' if get_settings().market_data.sparcero.configured else 'NOT_CONFIGURED')",
    )
    if status != "OK":
        raise RuntimeError(
            "Schlüsseldatei nicht lesbar; Dateirechte prüfen. Kein Schlüssel ausgegeben."
        )
    print(
        "Sparcero freigegeben. Der nächste vorgesehene Sammelabruf läuft automatisch; kein Neustart erforderlich."
    )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as err:
        print("Sparcero-Konfiguration fehlgeschlagen:", type(err).__name__)
        raise SystemExit(1) from None
