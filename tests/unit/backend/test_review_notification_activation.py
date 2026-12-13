"""Synthetic review-delivery opt-in through the existing managed deployment path."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from app.tools import legacy_issuer_deployment as legacy
from tests.unit.backend.test_indicative_monitoring_activation import (
    SECRET,
    FakeInstallation,
    tool,
)


def preview_fixture() -> dict[str, Any]:
    """One older episode per family, plus a pending terminal episode."""
    oldest = "2026-11-18T15:00:00+00:00"
    entry = {
        "open_episodes": 1,
        "without_notification": 1,
        "pending": 1,
        "delivered": 0,
        "failed": 0,
        "oldest_detected_at": oldest,
        "pending_terminal_alerts": 1,
    }
    deadline = {**entry, "pending": 0, "pending_terminal_alerts": 0}
    items = []
    for index, family in enumerate(("ENTRY", "DEADLINE", "ENTRY"), start=1):
        items.append(
            {
                "alert_id": str(UUID(int=index)),
                "position_id": str(UUID(int=20)),
                "trade_id": str(UUID(int=30)),
                "family": family,
                "kind": "POSITION_DATA_UNAVAILABLE",
                "detected_at": oldest,
                "alert_status": "RESOLVED" if index == 3 else "OPEN",
                "rule_version": "synthetic-review-v2",
                "notification_id": str(UUID(int=40)) if index == 3 else None,
                "notification_status": "PENDING" if index == 3 else None,
                "last_delivery": None,
            }
        )
    return {
        "schema_version": tool.PREVIEW_SCHEMA,
        "status": "PREVIEW_READY",
        "scope": "PROCESS_LOCAL_ALL_WORKSPACES",
        "read_only": True,
        "message_sent": False,
        "fingerprint": "a" * 64,
        "checked_at": "2026-12-11T15:00:00+00:00",
        "review_scope": tool.SCOPE,
        "notifications_enabled": False,
        "summary": {**entry, "open_episodes": 2, "without_notification": 2},
        "families": {"ENTRY": entry, "DEADLINE": deadline},
        "items": items,
        "notes": [],
    }


@pytest.fixture
def installation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeInstallation:
    fixture = FakeInstallation(
        tmp_path,
        monkeypatch,
        scope=tool.SCOPE,
        previous_activation=True,
        gettex_opt_in="true",
        notification_activation=True,
    )
    fixture.preview = preview_fixture()
    if any((parent / ".git").exists() for parent in (fixture.control, *fixture.control.parents)):
        pytest.skip(
            "Managed state must remain outside Git. This environment's temporary directory is "
            "inside Git; CI must run this case with the unchanged layout guard outside Git."
        )
    return fixture


def assert_unchanged(fixture: FakeInstallation) -> None:
    assert not fixture.mutations and not fixture.backups
    assert not (fixture.control / "pending").exists()
    assert fixture.h._line(fixture.control / "current-state") == str(fixture.old)


def monitoring_actions(fixture: FakeInstallation) -> list[str]:
    return [command[-1] for command in fixture.commands if "app.tools.monitoring_resume" in command]


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_notification_patch_changes_only_one_flag_and_preserves_private_bytes(newline: str) -> None:
    before = newline.join(
        [
            f"# {tool.NOTIFICATIONS_KEY}=false",
            f"{tool.SCOPE_KEY}={tool.SCOPE}",
            f"{tool.RUNNER_KEY}=true",
            f"export {tool.NOTIFICATIONS_KEY} = 'false' # reviewed",
            f"{tool.TELEGRAM_PREFIX}BOT_TOKEN='{SECRET}'",
            f"{tool.TELEGRAM_PREFIX}CHAT_ID='synthetic-existing-recipient'",
            "TRADING_WORKSPACE_MARKET_DATA__EODHD__ENABLED=false",
            "",
        ]
    )
    assert tool.patch_environment(before, notifications=True) == before.replace(
        "'false' # reviewed", "true # reviewed"
    )


@pytest.mark.parametrize(
    "assignment",
    [
        "true",
        "FALSE",
        "${OTHER}",
        "false\n" + tool.NOTIFICATIONS_KEY + "=false",
    ],
)
def test_notification_patch_rejects_ambiguous_or_already_enabled_flag(assignment: str) -> None:
    with pytest.raises(tool.ActivationError):
        tool.patch_environment(tool.NOTIFICATIONS_KEY + "=" + assignment, notifications=True)


@pytest.mark.parametrize(
    "key,value",
    [
        (tool.SCOPE_KEY, "INDICATIVE_ENTRY_V1"),
        (tool.SCOPE_KEY, "DISABLED"),
        (tool.RUNNER_KEY, "false"),
        (tool.TELEGRAM_PREFIX + "ENABLED", "false"),
        (tool.TELEGRAM_PREFIX + "BOT_TOKEN", ""),
        (tool.TELEGRAM_PREFIX + "CHAT_ID", None),
        (tool.NOTIFICATIONS_KEY, "true"),
    ],
)
def test_opt_in_requires_existing_v2_runner_recipient_and_disabled_delivery(
    installation: FakeInstallation, key: str, value: str | None
) -> None:
    before = copy.deepcopy(installation.before)
    before["services"]["backend"]["environment"][key] = value
    after = copy.deepcopy(before)
    after["services"]["backend"]["environment"][tool.NOTIFICATIONS_KEY] = "true"
    with pytest.raises(tool.ActivationError) as error:
        tool.validate_transition(installation.h, before, after, notifications=True)
    assert SECRET not in str(error.value)
    assert_unchanged(installation)


@pytest.mark.parametrize(
    "key,value",
    [
        (tool.SCOPE_KEY, "DISABLED"),
        (tool.RUNNER_KEY, "false"),
        (tool.TELEGRAM_PREFIX + "BOT_TOKEN", "synthetic-new-token"),
        (tool.TELEGRAM_PREFIX + "CHAT_ID", "synthetic-other-recipient"),
        ("TRADING_WORKSPACE_MARKET_DATA__EODHD__ENABLED", "true"),
        (legacy.GETTEX_AUTO_CONFIGURE, "false"),
    ],
)
def test_preview_never_authorizes_provider_recipient_or_scope_changes(
    installation: FakeInstallation, key: str, value: str
) -> None:
    after = copy.deepcopy(installation.before)
    after["services"]["backend"]["environment"].update({tool.NOTIFICATIONS_KEY: "true", key: value})
    with pytest.raises(tool.ActivationError, match="beyond the review delivery flag"):
        tool.validate_transition(installation.h, installation.before, after, notifications=True)
    assert_unchanged(installation)


def test_prepare_apply_preserves_seals_backups_compose_and_future_update_state(
    installation: FakeInstallation, capsys: pytest.CaptureFixture[str]
) -> None:
    f = installation
    original = {path.name: path.read_bytes() for path in f.old.iterdir()}
    state = tool.prepare(f.base, notifications=True)
    assert_unchanged(f)
    f.h._seal_entries(state, activation=True)
    transition = json.loads((state / "transition.json").read_text())
    assert transition["notification_preview"] == f.preview
    assert transition["operation"] == "activate-review-notifications"
    assert transition["operation_version"] == "review-notification-linux-operation-v1"
    assert transition["source_scope"] == transition["target_scope"] == tool.SCOPE
    output = capsys.readouterr()
    assert "notifications-apply" in output.out
    assert "künftig regulär entstehende Reviewmeldungen" in output.out
    assert "Ältester offener Hinweis: 18.11.2026 16:00:00 CET" in output.out
    assert "zwei getrennten Datenproblemen (Einstand und Produkttermin): 1" in output.out
    assert "Wartende Aufträge zu bereits beendeten Hinweisen: 1" in output.out
    assert SECRET not in output.out + output.err

    tool.apply(f.base, state, notifications=True)

    assert monitoring_actions(f) == ["preflight", "review-preview", "preflight", "review-preview"]
    assert {path.name: path.read_bytes() for path in f.old.iterdir()} == original
    assert (state / "environment.env").read_bytes() == original["environment.env"].replace(
        (tool.NOTIFICATIONS_KEY + "=false").encode(), (tool.NOTIFICATIONS_KEY + "=true").encode()
    )
    expected = copy.deepcopy(f.before)
    expected["services"]["backend"]["environment"][tool.NOTIFICATIONS_KEY] = "true"
    assert json.loads((state / "candidate.json").read_text()) == expected
    assert (state / "gettex-opt-in").read_bytes() == original["gettex-opt-in"]
    assert f.h._line(f.control / "current-state") == str(state)
    assert not (f.control / "pending").exists()
    assert (state.parent / "completed").is_file()
    assert (state / "backups-verified").is_file()
    assert len(f.mutations) == 3 and len(f.backups) == 4
    assert f.live[2]["Id"] == "id-database"
    assert all("--no-build" in command and "never" in command for command in f.mutations[1:])
    assert all(path.stat().st_mode & 0o077 == 0 for path in state.iterdir() if path.is_file())
    f.h._seal_entries(state, activation=True)
    assert f.h._previous_activation(state) is True
    # The normal follow-up validator understands this sealed state without
    # executing historical activation-tool bytes or changing deployment guards.
    f.h._validate_old(
        f.app, state, state / "operation.log", f.h._legacy(f.app), activation_state=True
    )
    output = capsys.readouterr()
    assert "Reviewzustellung eingeschaltet" in output.out
    assert "Noch kein abgeschlossener Prüfdurchlauf belegt" in output.out
    assert SECRET not in output.out + output.err
    commands_before = len(f.commands)
    with pytest.raises(ValueError):
        tool.apply(f.base, state, notifications=True)
    assert len(f.commands) == commands_before


def test_inventory_drift_returns_new_preview_before_any_service_or_configuration_change(
    installation: FakeInstallation, capsys: pytest.CaptureFixture[str]
) -> None:
    f = installation
    state = tool.prepare(f.base, notifications=True)
    sealed_preview = (state / "transition.json").read_bytes()
    sealed_inputs = (state / "inputs.sha256").read_bytes()
    f.preview["fingerprint"] = "b" * 64
    f.preview["checked_at"] = "2026-12-12T10:00:00+00:00"
    capsys.readouterr()
    with pytest.raises(tool.ActivationError, match="Reviewgrundlage geändert"):
        tool.apply(f.base, state, notifications=True)
    output = capsys.readouterr()
    assert "Aktualisierte Vorschau" in output.out
    assert "12.12.2026 11:00:00 CET" in output.out
    assert "notifications-prepare" in output.out
    assert "notifications-apply" not in output.out
    assert SECRET not in output.out + output.err
    assert (state / "transition.json").read_bytes() == sealed_preview
    assert (state / "inputs.sha256").read_bytes() == sealed_inputs
    assert not (state / "apply-started").exists()
    assert_unchanged(f)
    updated = tool.prepare(f.base, notifications=True)
    assert updated != state
    assert (
        json.loads((updated / "transition.json").read_text())["notification_preview"] == f.preview
    )


def test_new_read_time_alone_does_not_invalidate_confirmation(
    installation: FakeInstallation,
) -> None:
    state = tool.prepare(installation.base, notifications=True)
    installation.preview["checked_at"] = "2026-12-12T10:00:00+00:00"
    tool.apply(installation.base, state, notifications=True)
    assert installation.h._line(installation.control / "current-state") == str(state)


@pytest.mark.parametrize("phase", ["prepare", "apply"])
@pytest.mark.parametrize("field", ["telegram_enabled", "telegram_configured", "running"])
def test_loaded_telegram_and_runner_must_already_be_active(
    installation: FakeInstallation, phase: str, field: str
) -> None:
    f = installation
    state = tool.prepare(f.base, notifications=True) if phase == "apply" else None
    f.runtime_before[field] = False
    with pytest.raises(tool.ActivationError, match="Loaded review scope"):
        if state is None:
            tool.prepare(f.base, notifications=True)
        else:
            tool.apply(f.base, state, notifications=True)
    assert_unchanged(f)


@pytest.mark.parametrize("phase", ["prepare", "apply"])
def test_recipient_preflight_failure_stops_before_pending_or_backup(
    installation: FakeInstallation, phase: str, capsys: pytest.CaptureFixture[str]
) -> None:
    f = installation
    state = tool.prepare(f.base, notifications=True) if phase == "apply" else None
    f.preflight.update(configured_recipient_verified=False, private_error=SECRET)
    with pytest.raises(tool.ActivationError, match="could not be verified") as error:
        if state is None:
            tool.prepare(f.base, notifications=True)
        else:
            tool.apply(f.base, state, notifications=True)
    output = capsys.readouterr()
    assert SECRET not in str(error.value) + output.out + output.err
    assert_unchanged(f)


@pytest.mark.parametrize("field", ["BOT_TOKEN", "CHAT_ID"])
def test_recipient_configuration_drift_invalidates_prepared_confirmation(
    installation: FakeInstallation, field: str
) -> None:
    f = installation
    state = tool.prepare(f.base, notifications=True)
    f.before["services"]["backend"]["environment"][
        tool.TELEGRAM_PREFIX + field
    ] = "synthetic-changed"
    with pytest.raises(ValueError):
        tool.apply(f.base, state, notifications=True)
    assert_unchanged(f)


def test_notification_plan_cannot_be_applied_as_scope_activation(
    installation: FakeInstallation,
) -> None:
    f = installation
    state = tool.prepare(f.base, notifications=True)
    command_count = len(f.commands)
    with pytest.raises(tool.ActivationError, match="Unknown activation record"):
        tool.apply(f.base, state)
    assert len(f.commands) == command_count
    assert_unchanged(f)


def test_editing_sealed_preview_cannot_replace_the_confirmation(
    installation: FakeInstallation,
) -> None:
    f = installation
    state = tool.prepare(f.base, notifications=True)
    transition = json.loads((state / "transition.json").read_text())
    transition["notification_preview"]["fingerprint"] = "f" * 64
    f.h._write_json(state / "transition.json", transition)
    with pytest.raises(ValueError):
        tool.apply(f.base, state, notifications=True)
    assert_unchanged(f)


def test_failed_loaded_flag_verification_preserves_recovery_markers(
    installation: FakeInstallation,
) -> None:
    f = installation
    state = tool.prepare(f.base, notifications=True)
    f.runtime_after["review_notifications_enabled"] = False
    with pytest.raises(tool.ActivationError, match="Loaded review scope"):
        tool.apply(f.base, state, notifications=True)
    assert f.h._line(f.control / "pending") == str(state.parent)
    assert f.h._line(f.control / "current-state") == str(f.old)
    assert not (state / "deployed").exists()


@pytest.mark.parametrize(
    "malformation",
    [
        "schema",
        "enabled",
        "timestamp",
        "fingerprint",
        "family",
        "boolean_count",
        "missing_oldest",
        "oldest_drift",
        "family_count",
        "terminal_count",
        "item_count",
        "uuid",
        "duplicate",
        "closed_nonpending",
    ],
)
def test_invalid_or_inconsistent_preview_cannot_hide_episodes(malformation: str) -> None:
    value = preview_fixture()
    if malformation == "schema":
        value["schema_version"] = SECRET
    elif malformation == "enabled":
        value["notifications_enabled"] = True
    elif malformation == "timestamp":
        value["checked_at"] = "2026-12-11T15:00:00"
    elif malformation == "fingerprint":
        value["fingerprint"] = SECRET
    elif malformation == "family":
        del value["families"]["DEADLINE"]
    elif malformation == "boolean_count":
        value["families"]["DEADLINE"]["open_episodes"] = True
    elif malformation == "missing_oldest":
        del value["families"]["DEADLINE"]["oldest_detected_at"]
    elif malformation == "oldest_drift":
        value["families"]["DEADLINE"]["oldest_detected_at"] = value["checked_at"]
    elif malformation == "family_count":
        value["summary"]["open_episodes"] = 3
    elif malformation == "terminal_count":
        value["summary"]["pending_terminal_alerts"] = 0
    elif malformation == "item_count":
        value["items"].pop()
    elif malformation == "uuid":
        value["items"][0]["alert_id"] = SECRET
    elif malformation == "duplicate":
        value["items"].append(value["items"][0])
    else:
        value["items"][0]["alert_status"] = "INVALIDATED"
    with pytest.raises(tool.ActivationError) as error:
        tool._validate_preview(value)
    assert SECRET not in str(error.value)


def test_invalid_live_preview_aborts_apply_without_printing_payload(
    installation: FakeInstallation, capsys: pytest.CaptureFixture[str]
) -> None:
    f = installation
    state = tool.prepare(f.base, notifications=True)
    f.preview = {"error": SECRET}
    with pytest.raises(tool.ActivationError) as error:
        tool.apply(f.base, state, notifications=True)
    output = capsys.readouterr()
    assert SECRET not in str(error.value) + output.out + output.err
    assert_unchanged(f)


def test_cli_exposes_explicit_prepare_and_apply_without_prompt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    monkeypatch.setattr(tool.os, "getuid", lambda: 1000)
    monkeypatch.setattr(tool, "prepare", lambda *args, **kwargs: calls.append((args, kwargs)))
    monkeypatch.setattr(tool, "apply", lambda *args, **kwargs: calls.append((args, kwargs)))
    assert tool.main(["notifications-prepare", "--base", "/synthetic/base"]) == 0
    assert tool.main(["notifications-apply", "/synthetic/state", "--base", "/synthetic/base"]) == 0
    assert calls == [
        ((Path("/synthetic/base"),), {"notifications": True}),
        ((Path("/synthetic/base"), Path("/synthetic/state")), {"notifications": True}),
    ]
