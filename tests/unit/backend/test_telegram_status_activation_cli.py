"""Exercise the local status helper without Docker, tokens, or any transport."""

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

from app.core.config.settings import TelegramSettings


def test_cli_only_toggles_private_marker_via_existing_mount(
    tmp_path, monkeypatch, capsys
):
    script = (
        Path(__file__).resolve().parents[3]
        / "scripts/configure-telegram-status-linux.py"
    )
    spec = importlib.util.spec_from_file_location("telegram_status_helper", script)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    marker = tmp_path / module.NAME
    calls: list[tuple[str, ...]] = []

    def fake_docker(*args):
        calls.append(args)
        if args[:2] == ("inspect", "--format"):
            return json.dumps(
                [
                    {
                        "Type": "bind",
                        "Destination": module.TARGET,
                        "RW": False,
                        "Source": str(tmp_path),
                    }
                ]
            )
        if args[-2:] == ("id", "-u"):
            return str(os.geteuid())
        if args[-2:] == ("id", "-g"):
            return str(os.getegid())
        assert args[:4] == ("exec", module.CONTAINER, "python", "-c")
        if f"print(t.{module.MODE}_opt_in_file)" in args[4]:
            return f"{module.TARGET}/{module.NAME}\nTELEGRAM_CONFIGURED"
        assert f"{module.MODE}_opted_in" in args[4]
        settings = TelegramSettings(
            enabled=True,
            bot_token="synthetic",
            chat_id="synthetic",
            daily_status_opt_in_file=str(marker),
            scanner_status_opt_in_file=str(tmp_path / ".telegram-scanner-status"),
        )
        return "AKTIV" if getattr(settings, f"{module.MODE}_opted_in") else "INAKTIV"

    monkeypatch.setattr(module, "docker", fake_docker)

    def cli(*flags):
        monkeypatch.setattr(sys, "argv", [str(script), *flags])
        module.main()
        return capsys.readouterr().out

    assert "INAKTIV" in cli()
    assert not marker.exists()
    assert "AKTIV (kein Testversand)" in cli("--enable")
    assert marker.read_bytes() == b"enabled\n"
    assert marker.stat().st_mode & 0o777 == 0o600
    first = marker.stat().st_ino
    assert "AKTIV (kein Testversand)" in cli("--enable")
    assert marker.stat().st_ino == first
    assert "INAKTIV (kein Testversand)" in cli("--disable")
    assert not marker.exists()

    unrelated = tmp_path / "unrelated"
    unrelated.write_text("enabled\n")
    marker.symlink_to(unrelated)
    with pytest.raises(RuntimeError, match="Unerwartete Freigabedatei"):
        cli("--enable")
    assert marker.is_symlink() and unrelated.read_text() == "enabled\n"
    scanner_marker = tmp_path / ".telegram-scanner-status"
    assert "AKTIV" in cli("--scanner", "--enable")
    assert scanner_marker.exists() and marker.is_symlink()
    assert "INAKTIV" in cli("--scanner", "--disable")
    assert not scanner_marker.exists() and marker.is_symlink()
    assert calls  # only mocked Docker inspect/config checks were invoked
