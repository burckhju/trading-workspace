"""Synthetic aggregate status: distinct position/valuation/rule coverage."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from app.features.notification.service.status_formatter import format_status_preview
from app.features.operational_workspace.api.dtos import (
    OperationalPositionResponse,
    OperationalPositionsResponse,
)
from app.features.operational_workspace.service.rule_summary import RuleSummary

NOW = datetime(2026, 12, 30, 15, tzinfo=UTC)


def rule(kind: str, *, status: str = "CHECKED", reason: str = "WARRANT_BID_CHECKED") -> RuleSummary:
    return RuleSummary(
        kind=kind,  # type: ignore[arg-type]
        threshold=Decimal("1.25"),
        basis="WARRANT",
        currency="EUR",
        status=status,  # type: ignore[arg-type]
        reason=reason,
        checked_at=NOW - timedelta(minutes=5),
        source="SYNTHETIC",
        valid_until=NOW + timedelta(minutes=1),
    )


def row(*, rules=(), valued=True, **kwargs) -> OperationalPositionResponse:
    # Model validation is tested separately by real depot readers; keep the
    # synthetic rows minimal and explicitly populate every field the format uses.
    fields = dict(
        position_id=uuid4(),
        product_name="SYNTHETIC PRIVATE NAME",
        market_value=Decimal("9876.54") if valued else None,
        valuation_status="AVAILABLE",
        quote_age_limit_exceeded=False,
        analysis_warning=None,
        open_alert_types=(),
        quote_observed_at=NOW - timedelta(minutes=5),
        quote_delay_seconds=0,
        rule_checks=rules,
    )
    fields.update(kwargs)
    return OperationalPositionResponse.model_construct(**fields)


def test_price_coverage_is_not_rule_coverage_and_no_position_data_is_printed():
    positions = [
        row(rules=(rule("STOP"), rule("TARGET", status="TRIGGERED"))),
        row(
            rules=(
                rule("STOP"),
                rule("TARGET", status="UNCHECKED", reason="WARRANT_RULE_BID_REQUIRED"),
            ),
            valuation_status="INDICATIVE",
            quote_delay_seconds=None,
        ),
        row(
            rules=(
                rule(
                    "STOP",
                    status="UNCHECKED",
                    reason="GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE",
                ),
                rule(
                    "TARGET",
                    status="UNCHECKED",
                    reason="GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE",
                ),
            ),
            valuation_status="LAST_AVAILABLE",
            quote_observed_at=NOW - timedelta(days=1),
        ),
        row(valued=False),
    ]
    body = format_status_preview(
        OperationalPositionsResponse(generated_at=NOW, positions=positions)
    )
    for expected in (
        "kein Telegram-Versand",
        "Offene Positionen: 4",
        "Mit Bewertungswert: 3/4 (davon 2 verzögert",
        "Stop UND Ziel vollständig geprüft: 1/4",
        "Eingeschränkte oder fehlende Regelprüfung: 3/4",
        "Positionen mit festgestellter Regelauslösung: 1/4",
        "Planmäßige Handelspause: 1",
        "Kursdaten fehlen oder sind ungeeignet: 1",
        "Stop-/Zielregel fehlt oder ist nicht eindeutig: 1",
        "Kursalter bei belegter Quellzeit: 5 bis 1440 Min.",
    ):
        assert expected in body
    assert "9876.54" not in body
    assert "PRIVATE NAME" in body
    assert body.count("Tagesänderung nicht belegbar") == 4
    assert str(positions[0].position_id) not in body


def test_expired_or_missing_comparison_proof_and_duplicate_kinds_fail_closed():
    positions = [
        row(
            rules=(
                rule("STOP"),
                replace(rule("TARGET", status="TRIGGERED"), valid_until=NOW - timedelta(seconds=1)),
            )
        ),
        row(rules=(rule("STOP"), rule("STOP"), rule("TARGET"))),
        row(rules=(rule("STOP"), replace(rule("TARGET"), checked_at=None))),
    ]
    body = format_status_preview(
        OperationalPositionsResponse(generated_at=NOW, positions=positions)
    )
    assert "Stop UND Ziel vollständig geprüft: 0/3" in body
    assert "Positionen mit festgestellter Regelauslösung: 0/3" in body
    assert "Eingeschränkte oder fehlende Regelprüfung: 3/3" in body


def test_duplicate_position_identity_does_not_show_misleading_denominator():
    position = row()
    snapshot = OperationalPositionsResponse(generated_at=NOW, positions=[position, position])
    assert "nicht beurteilbar" in format_status_preview(snapshot)


def test_empty_status_never_claims_all_clear():
    snapshot = OperationalPositionsResponse(generated_at=NOW, positions=[])
    body = format_status_preview(snapshot)
    assert "Offene Positionen: 0" in body and "Stop UND Ziel vollständig geprüft: 0/0" in body
    assert "alles" not in body.lower()


def test_eighteen_priced_positions_does_not_hide_partial_check_or_unconfigured_rules():
    complete = [row(rules=(rule("STOP"), rule("TARGET"))) for _ in range(9)]
    part = row(
        rules=(rule("STOP"), rule("TARGET", status="UNCHECKED", reason="WARRANT_RULE_BID_REQUIRED"))
    )
    unconfirmed = [row() for _ in range(8)]
    snapshot = OperationalPositionsResponse(
        generated_at=NOW, positions=[*complete, part, *unconfirmed]
    )
    body = format_status_preview(snapshot)
    assert "Mit Bewertungswert: 18/18" in body
    assert "Stop UND Ziel vollständig geprüft: 9/18" in body
    assert "Eingeschränkte oder fehlende Regelprüfung: 9/18" in body
    assert "davon teilweise geprüft 1, ohne Regeln im Prüfstand 8" in body
