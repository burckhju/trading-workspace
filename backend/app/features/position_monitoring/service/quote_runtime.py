from app.core.di import ApplicationContainer
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.service.contracts import WarrantListingQuoteProvider
from app.features.market_data.service.errors import MarketDataNotFoundError
from app.features.market_data.service.retained_quotes import (
    QuoteResult,
    RetainedWarrantQuoteProvider,
)
from app.features.market_data.service.types import WarrantQuoteRequest
from app.features.position_monitoring.service.quote_sources import (
    MultiSourceWarrantQuoteResolver,
    NamedWarrantQuoteSource,
)


class _StoredWarrantQuoteProvider:
    """Adapt the saved-only read to the existing resolver without a network path."""

    def __init__(self, retained: RetainedWarrantQuoteProvider) -> None:
        self._retained = retained

    async def get_warrant_listing_quote(self, request: WarrantQuoteRequest) -> QuoteResult:
        result = await self._retained.read_saved(request)
        if result is None:
            raise MarketDataNotFoundError("WARRANT_SAVED_QUOTE_NOT_FOUND")
        return result


def build_warrant_quote_resolver(
    container: ApplicationContainer, *, stored_only: bool = False
) -> MultiSourceWarrantQuoteResolver:
    """Use shared acquisition, or an explicitly passive saved-observation resolver."""

    def source(
        provider: WarrantListingQuoteProvider | None, name: MarketDataProvider
    ) -> WarrantListingQuoteProvider | None:
        if provider is None:
            return None
        retained = RetainedWarrantQuoteProvider(
            container.database, provider, name, flights=container.quote_flights
        )
        return _StoredWarrantQuoteProvider(retained) if stored_only else retained

    vontobel_provider = source(container.vontobel, MarketDataProvider.VONTOBEL_MARKETS)
    stuttgart_settings = container.settings.market_data.stuttgart_delayed
    stuttgart_provider = source(container.stuttgart, MarketDataProvider.BOERSE_STUTTGART_DELAYED)
    stuttgart_reason = (
        "STUTTGART_DELAYED_DISABLED"
        if not stuttgart_settings.enabled
        else "STUTTGART_DELAYED_SCHEMA_NOT_VERIFIED"
    )
    gettex_provider = source(container.gettex, MarketDataProvider.GETTEX_DELAYED)
    gettex_reason = (
        "GETTEX_DELAYED_DISABLED"
        if not container.settings.market_data.gettex_delayed.enabled
        else "GETTEX_DELAYED_MAPPING_REQUIRED"
    )
    frankfurt_settings = container.settings.market_data.frankfurt
    morganstanley = getattr(container, "morganstanley", None)
    return MultiSourceWarrantQuoteResolver(
        (
            NamedWarrantQuoteSource(
                "MORGAN_STANLEY",
                source(morganstanley, MarketDataProvider.MORGAN_STANLEY),
                unavailable_reason="MORGAN_STANLEY_DISABLED" if morganstanley is None else None,
            ),
            NamedWarrantQuoteSource(
                "JPMORGAN",
                source(container.jpmorgan, MarketDataProvider.JPMORGAN),
                unavailable_reason="JPMORGAN_DISABLED" if container.jpmorgan is None else None,
            ),
            NamedWarrantQuoteSource(
                "FRANKFURT_QUOTES",
                source(container.frankfurt, MarketDataProvider.FRANKFURT_QUOTES),
                delayed=frankfurt_settings.feed_delay_seconds > 0,
                unavailable_reason="FRANKFURT_DISABLED",
            ),
            NamedWarrantQuoteSource(
                "VONTOBEL_MARKETS",
                vontobel_provider,
                unavailable_reason="VONTOBEL_MARKETS_DISABLED",
            ),
            NamedWarrantQuoteSource(
                "BOERSE_STUTTGART_DELAYED",
                stuttgart_provider,
                delayed=True,
                unavailable_reason=stuttgart_reason,
            ),
            NamedWarrantQuoteSource(
                "GETTEX_DELAYED",
                gettex_provider,
                delayed=True,
                unavailable_reason=gettex_reason,
            ),
        )
    )
