#!/usr/bin/env python3
"""Manage separate opt-ins for held equity mapping and display-only references."""

import argparse
import fcntl
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

CONTAINER = "trading-workspace-backend-1"
TARGET = "/var/lib/trading-workspace/xstu"


class Scope(NamedTuple):
    name: str
    marker: bytes
    settings_prefix: str


STOCKS = Scope(".eodhd-held-stocks", b"held-stocks-v1\n", "held_eodhd")
REFERENCES = Scope(".eodhd-held-references", b"held-references-v1\n", "held_references")


def docker(*args):
    return subprocess.check_output(
        ["docker", *args], text=True, stderr=subprocess.PIPE, timeout=30
    ).strip()


def local_directory():
    mounts = json.loads(docker("inspect", "--format", "{{json .Mounts}}", CONTAINER))
    matches = [mount for mount in mounts if mount.get("Destination") == TARGET]
    if len(matches) != 1 or matches[0].get("Type") != "bind" or matches[0].get("RW") is not False:
        raise RuntimeError("Kein eindeutiger schreibgeschützter Marktdatenordner.")
    source = Path(matches[0]["Source"])
    if not source.is_absolute() or source.resolve(strict=True) != source or source == Path("/"):
        raise RuntimeError("Unerwarteter Pfad zum Marktdatenordner.")
    return source


def backend_enabled(scope):
    prefix = scope.settings_prefix
    result = docker(
        "exec",
        CONTAINER,
        "python",
        "-c",
        "import json; from app.core.config.settings import get_settings; "
        "s = get_settings().market_data.refresh; "
        f"print(json.dumps([str(s.{prefix}_file), s.{prefix}_enabled]))",
    )
    filename, enabled = json.loads(result)
    if filename != f"{TARGET}/{scope.name}" or not isinstance(enabled, bool):
        raise RuntimeError("Installiertes Backend oder Freigabepfad passt nicht.")
    return enabled


def marker_info(directory, scope):
    try:
        info = os.stat(scope.name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o022:
        raise RuntimeError("Unsichere Freigabedatei. Keine Änderung.")
    fd = os.open(scope.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    with os.fdopen(fd, "rb") as handle:
        if (
            not os.path.samestat(info, os.fstat(fd))
            or handle.read(len(scope.marker) + 1) != scope.marker
        ):
            raise RuntimeError("Unbekannte Freigabedatei. Keine Änderung.")
    return info


def remove_marker(directory, scope, expected, *, rollback=False):
    current = os.stat(scope.name, dir_fd=directory, follow_symlinks=False)
    if not os.path.samestat(expected, current) or (
        not rollback and current.st_ctime_ns != expected.st_ctime_ns
    ):
        raise RuntimeError("Freigabedatei wurde zwischenzeitlich geändert.")
    os.unlink(scope.name, dir_fd=directory)


def enable(directory, scope):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(scope.name, flags, 0o600, dir_fd=directory)
    created = os.fstat(fd)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(scope.marker)
            handle.flush()
            os.fchmod(fd, 0o644)  # Non-secret marker, also readable by the backend UID.
        if not backend_enabled(scope):
            raise RuntimeError("Backend erkennt die Freigabe nicht. Aktivierung zurückgenommen.")
    except BaseException:
        remove_marker(directory, scope, created, rollback=True)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Automatische EODHD-Zuordnung für Aktien offener Positionen.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--references",
        action="store_true",
        help=(
            "Separate Freigabe für Schlusskurse derselben Aktie an einem anderen bestätigten "
            "Handelsplatz bei fehlender Zuordnung. Nur Anzeige. Abrufe benötigen zusätzlich "
            "die Freigabe für Bestandsaktien."
        ),
    )
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--status", action="store_true", help="Nur Status lesen (Standard)")
    actions.add_argument(
        "--enable", action="store_true", help="Freigeben. Folgeabrufe nutzen EODHD-Kontingent."
    )
    actions.add_argument("--disable", action="store_true", help="Freigabe zurücknehmen")
    args = parser.parse_args(argv)
    scope = REFERENCES if args.references else STOCKS
    directory = os.open(local_directory(), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        marker = marker_info(directory, scope)
        enabled = backend_enabled(scope)
        if args.disable and marker is not None:
            remove_marker(directory, scope, marker)
            enabled = backend_enabled(scope)
            if enabled:
                raise RuntimeError("Datei entfernt. Das Backend meldet weiterhin eine Freigabe.")
        elif enabled != (marker is not None):
            raise RuntimeError("Backend und lokale Freigabe stimmen nicht überein.")
        elif args.enable and not enabled:
            enable(directory, scope)
            enabled = True
    finally:
        os.close(directory)
    state = "aktiv" if enabled else "inaktiv"
    if args.references:
        print(f"EODHD-Referenzschlusskurse anderer Handelsplätze · Freigabe {state}.")
        if enabled:
            print(
                "Nur Anzeige bei fehlender Zuordnung. Keine Regelwarnungen. Abrufe benötigen "
                "zusätzlich die Freigabe für Bestandsaktien und nutzen EODHD-Kontingent."
            )
        return
    print(f"EODHD-Zuordnung für Aktien offener Positionen · Freigabe {state}.")
    if enabled:
        print("Weitere Abrufe nutzen EODHD-Kontingent. Zuordnungen und Kurse separat prüfen.")
    else:
        print("Zuordnungen und Kurse bleiben erhalten. Bestandsabrufe ohne gesonderte Automatik pausieren.")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as err:
        print(err, file=sys.stderr)
        raise SystemExit(1) from None
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print("Docker, installiertes Backend und lokale Dateirechte prüfen.", file=sys.stderr)
        raise SystemExit(1) from None
