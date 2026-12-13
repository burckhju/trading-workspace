"""Stable application-service errors for FT-001."""

from __future__ import annotations

from uuid import UUID


class ServiceError(RuntimeError):
    code = "SERVICE_ERROR"

    def __init__(self, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.field = field


class WorkspaceNotFound(ServiceError):
    code = "WORKSPACE_NOT_FOUND"


class UnderlyingNotFound(ServiceError):
    code = "UNDERLYING_NOT_FOUND"


class ListingNotFound(ServiceError):
    code = "LISTING_NOT_FOUND"


class TradingVenueNotFound(ServiceError):
    code = "TRADING_VENUE_NOT_FOUND"


class DuplicateTradingVenueMic(ServiceError):
    code = "TRADING_VENUE_DUPLICATE_MIC"


class TradingVenueConcurrentModification(ServiceError):
    code = "TRADING_VENUE_CONCURRENT_MODIFICATION"


class IssuerNotFound(ServiceError):
    code = "ISSUER_NOT_FOUND"


class DuplicateIssuerLei(ServiceError):
    code = "ISSUER_DUPLICATE_LEI"


class IssuerConcurrentModification(ServiceError):
    code = "ISSUER_CONCURRENT_MODIFICATION"


class CurrencyNotFound(ServiceError):
    code = "CURRENCY_NOT_FOUND"


class InactiveReferenceData(ServiceError):
    code = "REFERENCE_DATA_INACTIVE"


class DuplicateUnderlyingIdentifier(ServiceError):
    """A rejected write may identify one compatible existing workspace owner."""

    def __init__(
        self,
        message: str,
        *,
        field: str | None = None,
        existing_underlying_id: UUID | None = None,
        identity_conflict: bool = False,
    ) -> None:
        super().__init__(message, field=field)
        self.existing_underlying_id = existing_underlying_id
        self.identity_conflict = identity_conflict


class DuplicateIsin(DuplicateUnderlyingIdentifier):
    code = "UNDERLYING_DUPLICATE_ISIN"


class DuplicateWkn(DuplicateUnderlyingIdentifier):
    code = "UNDERLYING_DUPLICATE_WKN"


class DuplicateMarketTicker(DuplicateUnderlyingIdentifier):
    code = "LISTING_DUPLICATE_MARKET_TICKER"


class UnderlyingDeleteReferenced(ServiceError):
    code = "UNDERLYING_DELETE_REFERENCED"

    def __init__(self, message: str, *, references: tuple[UsageReference, ...]) -> None:
        super().__init__(message)
        self.references = references


from app.features.market.service.types import UsageReference  # noqa: E402
