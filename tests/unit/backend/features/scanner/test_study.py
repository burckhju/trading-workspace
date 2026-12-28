"""Private study evidence, separate from the published US scanner model."""

from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.features.analysis.domain.breadth import ClosingBreadth
from app.features.scanner.inputs import ScannerInput, roster_digest
from app.features.scanner.service import screen
from app.features.scanner.study import breadth_preview
from app.features.scanner.template import synthetic_template


@pytest.fixture
def archive():
    data = synthetic_template()
    data.universe_scope = "COMPLETE"
    data.expected_member_count = len(data.members)
    for member, isin in zip(data.members, ["US0000000002", "US0000000010"], strict=True):
        member.isin = isin
        member.mic = "XNAS"
    for sector in data.sectors:
        for i, row in enumerate(sector.flows):
            row.file_date = row.date
            row.reported_at = row.known_at
            row.prior_aum_date = data.sessions[-21 + i]
            row.prior_aum_file_date = row.date
            row.prior_aum_reported_at = row.known_at
    return {
        **data.model_dump(),
        "study": {
            "source": "synthetic-archive-v1",
            "as_of": data.as_of,
            "known_at": data.known_at,
            "roster_sha256": roster_digest(data.members),
            "history_rights": "PERMITTED",
            "rights_reference": "synthetic-offline",
            "adjustments_reference": "synthetic-adjustments-v1",
        },
    }


def test_unchanged_inputs_replay_and_new_archive_does_not_change_frozen_groups(archive):
    original = ScannerInput.model_validate(archive)
    study = screen(original)["study"]
    assert study == screen(ScannerInput.model_validate_json(original.model_dump_json()))["study"]
    assert study["denominator"] == 2 and study["evaluated_count"] == 0
    assert study["not_evaluable"] == ["DEMO-A", "DEMO-B"]
    assert study["gaps"] == ["INCOMPLETE_TECHNICAL_COVERAGE", "SYNTHETIC"]
    assert len(study["observation_sessions"]) == 21
    archive["sectors"][0]["flows"][0]["net_flow_usd"] = 0
    zero = screen(ScannerInput.model_validate(archive))
    assert "INCOMPLETE_FLOWS" not in zero["study"]["gaps"]
    archive["sectors"][0]["flows"].pop(0)
    missing = screen(ScannerInput.model_validate(archive))["study"]
    assert missing["with_flow"] is None and "INCOMPLETE_FLOWS" in missing["gaps"]
    assert study["with_flow"] == [] and study["archive"] == original.study.model_dump(mode="json")


@pytest.mark.parametrize("attribute", ["symbol", "sector", "mic"])
def test_same_size_survivor_roster_or_new_gics_is_not_historical_evidence(archive, attribute):
    archive["members"][0][attribute] = {"symbol": "OTHER", "sector": "45", "mic": "XNYS"}[attribute]
    with pytest.raises(ValidationError, match="Indexbeleg"):
        ScannerInput.model_validate(archive)


def test_late_archive_delisting_and_postdated_publication_are_rejected(archive):
    archive["study"]["known_at"] += timedelta(seconds=1)
    with pytest.raises(ValidationError, match="Kenntnisstichtag"):
        ScannerInput.model_validate(archive)
    archive["study"]["known_at"] = archive["known_at"]
    archive["members"][0]["valid_to"] = archive["as_of"]
    with pytest.raises(ValidationError, match="gültiges Mitglied"):
        ScannerInput.model_validate(archive)
    archive["members"][0]["valid_to"] = None
    archive["sectors"][0]["flows"][-1]["reported_at"] += timedelta(seconds=1)
    with pytest.raises(ValidationError, match="Flussmeldung"):
        ScannerInput.model_validate(archive)


def test_aum_requires_previous_session_and_publication_is_not_receipt(archive):
    row = archive["sectors"][0]["flows"][0]
    row["prior_aum_date"] = row["date"]
    with pytest.raises(ValidationError, match="Fondsvermögen"):
        ScannerInput.model_validate(archive)
    row["reported_at"] = row["prior_aum_reported_at"] = None
    row["prior_aum_date"] = row["prior_aum_file_date"] = None
    result = screen(ScannerInput.model_validate(archive))
    assert "MISSING_PUBLICATION_XLE" in result["study"]["gaps"]
    assert "MISSING_PRIOR_AUM_XLE" in result["study"]["gaps"]


def test_history_rights_denied_or_unproven(archive):
    archive["study"]["history_rights"] = "DENIED"
    with pytest.raises(ValidationError, match="Datenrechte"):
        ScannerInput.model_validate(archive)
    archive["study"]["history_rights"] = "UNKNOWN"
    data = ScannerInput.model_validate(archive)
    assert "HISTORY_RIGHTS_UNCONFIRMED" in screen(data)["study"]["gaps"]
    assert breadth_preview(data) is None


def test_breadth_requires_every_pair_but_no_model_or_etf_flow(archive):
    archive["sectors"] = []
    data = ScannerInput.model_validate(archive)
    assert breadth_preview(data) == ClosingBreadth(2, 2, 0, 0)
    first, second = [p for p in archive["prices"] if p["symbol"].startswith("DEMO")]
    for series, index in [(first, -2), (second, -3)]:
        value = series["closes"][index]["close"]
        series["closes"][-1].update(open=value, high=value, low=value, close=value)
    assert breadth_preview(ScannerInput.model_validate(archive)) == ClosingBreadth(2, 0, 1, 1)
    second["closes"][-2]["quality_status"] = "UNKNOWN"
    assert breadth_preview(ScannerInput.model_validate(archive)) is None
    second["closes"].pop(-2)
    assert breadth_preview(ScannerInput.model_validate(archive)) is None
    assert breadth_preview(synthetic_template()) is None


def test_legacy_v1_payload_is_unchanged_on_reload_and_has_no_inferred_study():
    source = synthetic_template().model_dump(mode="json", exclude_none=True)
    assert "study" not in source
    data = ScannerInput.model_validate(source)
    assert data.model_dump(mode="json", exclude_none=True) == source
    record = screen(data)["study"]
    assert record["archive"] is None
    assert "HISTORY_RIGHTS_UNCONFIRMED" in record["gaps"]
    assert "MISSING_PUBLICATION_XLE" in record["gaps"]
