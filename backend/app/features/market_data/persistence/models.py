"""SQLAlchemy persistence mappings for provider mappings and EOD prices."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.features.market_data.domain.enums import (
    MappingStatus,
    MarketDataProvider,
    PriceType,
    QualityStatus,
)


def _enum(enum_type: type[Any], *, length: int) -> Enum:
    return Enum(
        enum_type,
        native_enum=False,
        length=length,
        values_callable=lambda members: [m.value for m in members],
        validate_strings=True,
    )


class ProviderInstrumentMappingModel(Base):
    """Persisted provider symbol assigned to one internal market-data identity."""

    __tablename__ = "provider_instrument_mappings"
    __table_args__ = (
        UniqueConstraint(
            "provider",
            "listing_id",
            name="uq_provider_instrument_mappings_provider_listing",
        ),
        UniqueConstraint(
            "provider",
            "market_data_instrument_id",
            name="uq_provider_instrument_mappings_provider_instrument",
        ),
        UniqueConstraint(
            "provider",
            "provider_exchange_code",
            "provider_symbol",
            name="uq_provider_instrument_mappings_provider_symbol",
        ),
        CheckConstraint("version >= 1", name="version_positive"),
        CheckConstraint("length(trim(provider_symbol)) > 0", name="provider_symbol_not_blank"),
        CheckConstraint(
            "length(trim(provider_exchange_code)) > 0",
            name="provider_exchange_code_not_blank",
        ),
        CheckConstraint(
            "listing_id IS NOT NULL OR market_data_instrument_id IS NOT NULL",
            name="internal_owner",
        ),
        Index("ix_provider_instrument_mappings_workspace_status", "workspace_id", "status"),
        Index(
            "ix_provider_instrument_mappings_workspace_instrument",
            "workspace_id",
            "market_data_instrument_id",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="RESTRICT"), nullable=False
    )
    listing_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), nullable=True
    )
    market_data_instrument_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("market_data_instruments.id", ondelete="RESTRICT"), nullable=True
    )
    provider: Mapped[MarketDataProvider] = mapped_column(
        _enum(MarketDataProvider, length=30), nullable=False
    )
    provider_symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_exchange_code: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[MappingStatus] = mapped_column(_enum(MappingStatus, length=20), nullable=False)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    validation_message: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)

    __mapper_args__ = {  # noqa: RUF012
        "version_id_col": version,
        "version_id_generator": False,
    }


class WarrantProviderMappingModel(Base):
    """Provider symbol assigned to one FT-004 WarrantListing."""

    __tablename__ = "warrant_provider_mappings"
    __table_args__ = (
        UniqueConstraint(
            "provider", "warrant_listing_id", name="uq_warrant_provider_mappings_provider_listing"
        ),
        UniqueConstraint(
            "provider",
            "provider_exchange_code",
            "provider_symbol",
            name="uq_warrant_provider_mappings_provider_symbol",
        ),
        CheckConstraint("version >= 1", name="version_positive"),
        CheckConstraint("length(trim(provider_symbol)) > 0", name="provider_symbol_not_blank"),
        CheckConstraint(
            "length(trim(provider_exchange_code)) > 0", name="provider_exchange_code_not_blank"
        ),
        Index("ix_warrant_provider_mappings_workspace_status", "workspace_id", "status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="RESTRICT"), nullable=False
    )
    warrant_listing_id: Mapped[UUID] = mapped_column(
        ForeignKey("warrant_listings.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[MarketDataProvider] = mapped_column(
        _enum(MarketDataProvider, length=30), nullable=False
    )
    provider_symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_exchange_code: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[MappingStatus] = mapped_column(_enum(MappingStatus, length=20), nullable=False)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    validation_message: Mapped[str | None] = mapped_column(String(500))
    identity_evidence: Mapped[dict[str, Any] | None] = mapped_column(
        JSON(none_as_null=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)

    __mapper_args__ = {  # noqa: RUF012
        "version_id_col": version,
        "version_id_generator": False,
    }


class PositionQuoteSourceSelectionModel(Base):
    """One auditable source decision for a position; health is derived separately."""

    __tablename__ = "position_quote_source_selections"
    __table_args__ = (
        CheckConstraint(
            "selection_status IN ('SELECTED','NO_VERIFIED_QUOTE_SOURCE','AMBIGUOUS_SOURCE')",
            name="selection_status_valid",
        ),
        CheckConstraint(
            "(selection_status = 'SELECTED' "
            "AND warrant_listing_id IS NOT NULL "
            "AND warrant_provider_mapping_id IS NOT NULL "
            "AND provider IS NOT NULL "
            "AND identity_key IS NOT NULL "
            "AND mapping_version IS NOT NULL) "
            "OR "
            "(selection_status <> 'SELECTED' "
            "AND warrant_listing_id IS NULL "
            "AND warrant_provider_mapping_id IS NULL "
            "AND provider IS NULL "
            "AND identity_key IS NULL "
            "AND mapping_version IS NULL)",
            name="selected_route_consistent",
        ),
        CheckConstraint(
            "(warrant_provider_mapping_id IS NULL AND mapping_version IS NULL) "
            "OR "
            "(warrant_provider_mapping_id IS NOT NULL AND mapping_version IS NOT NULL)",
            name="mapping_version_consistent",
        ),
        CheckConstraint(
            "superseded_at IS NULL OR superseded_at >= selected_at",
            name="superseded_not_before_selected",
        ),
        Index(
            "ix_position_quote_source_selections_workspace_position",
            "workspace_id",
            "position_id",
        ),
        Index(
            "uq_position_quote_source_selections_active_position",
            "workspace_id",
            "position_id",
            unique=True,
            postgresql_where=text("superseded_at IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="RESTRICT"), nullable=False
    )
    position_id: Mapped[UUID] = mapped_column(
        ForeignKey("positions.id", ondelete="RESTRICT"), nullable=False
    )
    warrant_listing_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("warrant_listings.id", ondelete="RESTRICT"), nullable=True
    )
    warrant_provider_mapping_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("warrant_provider_mappings.id", ondelete="RESTRICT"), nullable=True
    )
    provider: Mapped[str | None] = mapped_column(String(30))
    identity_key: Mapped[str | None] = mapped_column(String(64))
    mapping_version: Mapped[int | None] = mapped_column(Integer)
    selection_status: Mapped[str] = mapped_column(String(32), nullable=False)
    selection_reason: Mapped[str] = mapped_column(String(100), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    selected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WarrantQuoteObservationModel(Base):
    """Last validated observation per workspace, listing and provider; no expiry."""

    __tablename__ = "warrant_quote_observations"

    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="RESTRICT"), primary_key=True
    )
    warrant_listing_id: Mapped[UUID] = mapped_column(
        ForeignKey("warrant_listings.id", ondelete="CASCADE"), primary_key=True
    )
    provider: Mapped[str] = mapped_column(String(30), primary_key=True)
    identity_key: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    last_refresh_error: Mapped[str | None] = mapped_column(String(140), nullable=True)


class WarrantMarketStatusObservationModel(Base):
    """Append-only source status facts and delivery gaps, independent of prices."""

    __tablename__ = "warrant_market_status_observations"
    __table_args__ = (
        UniqueConstraint("workspace_id", "fingerprint", name="uq_warrant_status_fact"),
        CheckConstraint("kind IN ('STATUS','GAP')", name="warrant_status_kind"),
        CheckConstraint(
            "(kind = 'STATUS' AND observed_at IS NOT NULL AND original IS NOT NULL "
            "AND retrieved_at IS NOT NULL AND reason IS NULL) OR "
            "(kind = 'GAP' AND observed_at IS NULL AND original IS NULL AND reason IS NOT NULL)",
            name="warrant_status_payload_kind",
        ),
        CheckConstraint("retrieved_at <= captured_at", name="warrant_status_receipt_order"),
        CheckConstraint("observed_at <= retrieved_at", name="warrant_status_original_order"),
        Index(
            "ix_warrant_status_route_event",
            "workspace_id",
            "warrant_listing_id",
            "provider",
            "identity_key",
            "observed_at",
        ),
        Index(
            "ix_warrant_status_capture",
            "workspace_id",
            "warrant_listing_id",
            "captured_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="RESTRICT"))
    warrant_id: Mapped[UUID] = mapped_column(ForeignKey("warrants.id", ondelete="RESTRICT"))
    warrant_listing_id: Mapped[UUID] = mapped_column(
        ForeignKey("warrant_listings.id", ondelete="RESTRICT")
    )
    provider: Mapped[str] = mapped_column(String(30))
    identity_key: Mapped[str] = mapped_column(String(64))
    isin: Mapped[str] = mapped_column(String(12))
    venue_mic: Mapped[str] = mapped_column(String(4))
    fingerprint: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(10))
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retrieved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_contract: Mapped[str | None] = mapped_column(String(100))
    source_reference: Mapped[str | None] = mapped_column(String(200))
    original: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))
    reason: Mapped[str | None] = mapped_column(String(140))


class WarrantQuoteSampleModel(Base):
    """First completed capture per UTC five-minute slot and verified source identity."""

    __tablename__ = "warrant_quote_samples"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id",
            "warrant_listing_id",
            "provider",
            "identity_key",
            "slot_at",
            name="uq_warrant_quote_sample_slot",
        ),
        Index("ix_warrant_quote_sample_product_time", "workspace_id", "warrant_id", "captured_at"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="RESTRICT"))
    warrant_id: Mapped[UUID] = mapped_column(ForeignKey("warrants.id", ondelete="RESTRICT"))
    warrant_listing_id: Mapped[UUID] = mapped_column(
        ForeignKey("warrant_listings.id", ondelete="RESTRICT")
    )
    provider: Mapped[str] = mapped_column(String(30))
    identity_key: Mapped[str] = mapped_column(String(64))
    isin: Mapped[str] = mapped_column(String(12))
    slot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    day_utc: Mapped[date] = mapped_column(Date)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str | None] = mapped_column(String(140))
    quote_fingerprint: Mapped[str | None] = mapped_column(String(64))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)


class DailyPriceModel(Base):
    """Persisted provider-independent completed end-of-day price."""

    __tablename__ = "daily_prices"
    __table_args__ = (
        UniqueConstraint(
            "listing_id",
            "trading_date",
            "price_type",
            name="uq_daily_prices_listing_date_type",
        ),
        UniqueConstraint(
            "market_data_instrument_id",
            "trading_date",
            "price_type",
            name="uq_daily_prices_instrument_date_type",
        ),
        CheckConstraint(
            "listing_id IS NOT NULL OR market_data_instrument_id IS NOT NULL",
            name="internal_owner",
        ),
        CheckConstraint("open > 0", name="open_positive"),
        CheckConstraint("high > 0", name="high_positive"),
        CheckConstraint("low > 0", name="low_positive"),
        CheckConstraint("close > 0", name="close_positive"),
        CheckConstraint(
            "adjusted_close IS NULL OR adjusted_close > 0",
            name="adjusted_close_positive",
        ),
        CheckConstraint("volume IS NULL OR volume >= 0", name="volume_non_negative"),
        CheckConstraint("low <= high", name="low_not_above_high"),
        CheckConstraint("open BETWEEN low AND high", name="open_in_range"),
        CheckConstraint("close BETWEEN low AND high", name="close_in_range"),
        Index("ix_daily_prices_listing_date", "listing_id", "trading_date"),
        Index(
            "ix_daily_prices_instrument_date",
            "market_data_instrument_id",
            "trading_date",
        ),
        Index("ix_daily_prices_workspace_date", "workspace_id", "trading_date"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="RESTRICT"), nullable=False
    )
    listing_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), nullable=True
    )
    market_data_instrument_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("market_data_instruments.id", ondelete="RESTRICT"), nullable=True
    )
    trading_date: Mapped[date] = mapped_column(Date, nullable=False)
    open: Mapped[Decimal] = mapped_column(Numeric(24, 10), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(24, 10), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(24, 10), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(24, 10), nullable=False)
    adjusted_close: Mapped[Decimal | None] = mapped_column(Numeric(24, 10))
    volume: Mapped[Decimal | None] = mapped_column(Numeric(30, 6))
    currency: Mapped[str] = mapped_column(
        String(3), ForeignKey("currencies.code", ondelete="RESTRICT"), nullable=False
    )
    provider: Mapped[MarketDataProvider] = mapped_column(
        _enum(MarketDataProvider, length=30), nullable=False
    )
    provider_symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    quality_status: Mapped[QualityStatus] = mapped_column(
        _enum(QualityStatus, length=20), nullable=False
    )
    warnings: Mapped[str] = mapped_column(String(2000), nullable=False, default="")
    price_type: Mapped[PriceType] = mapped_column(_enum(PriceType, length=20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SparceroObservationModel(Base):
    """Post-trade evidence only; never a provider mapping, BID or quote sample."""

    __tablename__ = "sparcero_trade_observations"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id",
            "warrant_id",
            "isin",
            "venue_mic",
            "currency",
            "observed_at",
            "price_kind",
            name="uq_sparcero_trade_observation",
        ),
        CheckConstraint("price > 0", name="sparcero_price_positive"),
        CheckConstraint("observed_at <= retrieved_at", name="sparcero_time_order"),
        CheckConstraint(
            "price_kind IN ('LAST_TRADE', 'PREVIOUS_CLOSE')", name="sparcero_price_kind"
        ),
        Index("ix_sparcero_observation_warrant_time", "workspace_id", "warrant_id", "observed_at"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="RESTRICT"))
    warrant_id: Mapped[UUID] = mapped_column(ForeignKey("warrants.id", ondelete="RESTRICT"))
    isin: Mapped[str] = mapped_column(String(12), nullable=False)
    venue_mic: Mapped[str] = mapped_column(String(4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    price_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(24, 10), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SparceroPollSlotModel(Base):
    """Durable claim prevents extra scheduled batches across process restarts."""

    __tablename__ = "sparcero_poll_slots"
    trading_date: Mapped[date] = mapped_column(Date, primary_key=True)
    slot: Mapped[int] = mapped_column(Integer, primary_key=True)
    claimed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    instruments_requested: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    instruments_observed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    recent_observed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    historical_observed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class LeewayClosePollModel(Base):
    """One durable free-only batch claim per reviewed gettex session."""

    __tablename__ = "leeway_close_polls"
    trading_date: Mapped[date] = mapped_column(Date, primary_key=True)
    claimed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    session_close: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    requested: Mapped[int] = mapped_column(Integer, nullable=False)
    attempted: Mapped[int] = mapped_column(Integer, nullable=False)
    observed: Mapped[int] = mapped_column(Integer, nullable=False)


class LeewayCloseReferenceModel(Base):
    """Separate last-provider-price reference, never a quote mapping or BID observation."""

    __tablename__ = "leeway_close_references"
    __table_args__ = (
        CheckConstraint("price > 0", name="leeway_close_price_positive"),
        CheckConstraint("observed_at <= retrieved_at", name="leeway_close_time_order"),
        CheckConstraint("delayed", name="leeway_close_delayed"),
        Index("ix_leeway_close_warrant_day", "workspace_id", "warrant_id", "trading_date"),
    )
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="RESTRICT"), primary_key=True
    )
    warrant_id: Mapped[UUID] = mapped_column(
        ForeignKey("warrants.id", ondelete="RESTRICT"), primary_key=True
    )
    isin: Mapped[str] = mapped_column(String(12), primary_key=True)
    trading_date: Mapped[date] = mapped_column(
        Date,
        ForeignKey("leeway_close_polls.trading_date", ondelete="RESTRICT"),
        primary_key=True,
    )
    mic: Mapped[str] = mapped_column(String(4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(24, 10), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    delayed: Mapped[bool] = mapped_column(nullable=False)
    stale: Mapped[bool | None] = mapped_column()
