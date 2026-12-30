"""Environment-based application settings."""

import re
from enum import StrEnum
from functools import lru_cache
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.config.frankfurt import FrankfurtQuoteSettings
from app.core.config.gettex import GettexDelayedSettings
from app.core.config.jpmorgan import JPMorganSettings
from app.core.config.morganstanley import MorganStanleySettings


class Environment(StrEnum):
    """Supported runtime environments."""

    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class StuttgartDelayedSourceMode(StrEnum):
    """Supported transport sources for verified XSTU delayed payloads."""

    INDEX = "index"
    LOCAL_DIRECTORY = "local_directory"
    DIRECT_URL = "direct_url"


class VontobelMarketsSettings(BaseModel):
    """Transport settings for the official Vontobel Markets product payload."""

    enabled: bool = False
    base_url: str = "https://markets.vontobel.com"
    culture: str = "de-de"
    timeout_seconds: Annotated[float, Field(gt=0, le=60)] = 15.0

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: str) -> str:
        from urllib.parse import urlparse

        normalized = value.rstrip("/")
        parsed = urlparse(normalized)
        if parsed.scheme != "https" or parsed.hostname != "markets.vontobel.com":
            raise ValueError("Vontobel Markets base_url must use the official HTTPS host")
        return normalized

    @field_validator("culture")
    @classmethod
    def validate_culture(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[a-z]{2}-[a-z]{2}", normalized):
            raise ValueError("Vontobel Markets culture must use ll-cc format")
        return normalized


class EodhdSettings(BaseModel):
    """Validated transport settings for the optional EODHD provider."""

    enabled: bool = False
    base_url: str = "https://eodhd.com/api"
    api_key: SecretStr | None = None
    connect_timeout_seconds: Annotated[float, Field(gt=0, le=30)] = 5.0
    read_timeout_seconds: Annotated[float, Field(gt=0, le=60)] = 15.0
    write_timeout_seconds: Annotated[float, Field(gt=0, le=30)] = 5.0
    pool_timeout_seconds: Annotated[float, Field(gt=0, le=30)] = 5.0
    daily_call_limit: Annotated[int, Field(ge=1)] = 100_000
    daily_call_safety_reserve: Annotated[int, Field(ge=0)] = 1_000
    requests_per_minute: Annotated[int, Field(ge=1)] = 1_000
    historical_eod_call_cost: Annotated[int, Field(ge=1)] = 1
    historical_cache_ttl_seconds: Annotated[int, Field(ge=1)] = 86_400
    latest_cache_ttl_seconds: Annotated[int, Field(ge=1)] = 900
    retry_max_attempts: Annotated[int, Field(ge=1, le=10)] = 3
    retry_base_delay_seconds: Annotated[float, Field(ge=0, le=30)] = 0.5
    retry_max_retry_after_seconds: Annotated[float, Field(ge=0, le=300)] = 30.0
    retry_total_timeout_seconds: Annotated[float, Field(gt=0, le=300)] = 45.0
    rate_limit_burst_capacity: Annotated[int, Field(ge=1)] = 10

    @field_validator("daily_call_safety_reserve")
    @classmethod
    def validate_daily_call_safety_reserve(cls, value: int, info: object) -> int:
        data = getattr(info, "data", {})
        limit = data.get("daily_call_limit", 100_000)
        if value >= limit:
            raise ValueError("daily_call_safety_reserve must be below daily_call_limit")
        return value

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: str) -> str:
        from urllib.parse import urlparse

        normalized = value.rstrip("/")
        parsed = urlparse(normalized)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("EODHD base_url must be an absolute HTTPS URL")
        return normalized

    @field_validator("api_key")
    @classmethod
    def normalize_api_key(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None
        secret = value.get_secret_value().strip()
        return SecretStr(secret) if secret else None


class StuttgartDelayedSettings(BaseModel):
    """Fail-closed configuration for the verified official XSTU delayed feed."""

    enabled: bool = False
    source_mode: StuttgartDelayedSourceMode = StuttgartDelayedSourceMode.INDEX
    index_url: str = (
        "https://www.boerse-stuttgart.de/de-de/fuer-geschaeftspartner/reports/"
        "mifir-ii-delayed-data/xstu-pre-trade/"
    )
    local_directory: str | None = None
    local_file_pattern: str = "XSTU-pretrade-*.json.gz"
    direct_url: str | None = None
    schema_version: str | None = "xstu-pretrade-flat-2026-09-04"
    records_path: str | None = "$"
    isin_field: str | None = "Isin"
    mic_field: str | None = "VenueOfPublication"
    bid_field: str | None = "Bid"
    ask_field: str | None = "Ask"
    currency_field: str | None = "PriceCurrency"
    observed_at_field: str | None = "TransactionTime"
    timeout_seconds: Annotated[float, Field(gt=0, le=60)] = 15.0

    @field_validator("index_url")
    @classmethod
    def validate_index_url(cls, value: str) -> str:
        from urllib.parse import urlparse

        normalized = value.strip()
        parsed = urlparse(normalized)
        if parsed.scheme != "https" or parsed.hostname not in {
            "www.boerse-stuttgart.de",
            "boerse-stuttgart.de",
        }:
            raise ValueError("Stuttgart delayed index_url must use the official HTTPS host")
        return normalized

    @field_validator("direct_url")
    @classmethod
    def validate_direct_url(cls, value: str | None) -> str | None:
        from urllib.parse import urlparse

        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            return None
        parsed = urlparse(normalized)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("Stuttgart delayed direct_url must be an absolute HTTPS URL")
        return normalized

    @field_validator("local_directory")
    @classmethod
    def normalize_local_directory(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @property
    def has_verified_schema(self) -> bool:
        """Only the complete verified flat XSTU mapping is activation-ready."""
        required = (
            self.schema_version,
            self.records_path,
            self.isin_field,
            self.mic_field,
            self.bid_field,
            self.ask_field,
            self.currency_field,
            self.observed_at_field,
        )
        return all(value is not None and value.strip() for value in required)

    @property
    def has_source_configuration(self) -> bool:
        """Return whether the selected transport mode has the required source configured."""
        if self.source_mode == StuttgartDelayedSourceMode.INDEX:
            return True
        if self.source_mode == StuttgartDelayedSourceMode.LOCAL_DIRECTORY:
            return self.local_directory is not None
        if self.source_mode == StuttgartDelayedSourceMode.DIRECT_URL:
            return self.direct_url is not None
        return False


class MarketDataRefreshSettings(BaseModel):
    """Opt-in catalog discovery and refresh, independent of trading decisions."""

    enabled: bool = False
    workspace_id: UUID = UUID("00000000-0000-4000-8000-000000000001")
    warrants_interval_seconds: Annotated[int, Field(ge=60, le=86_400)] = 900
    underlyings_interval_seconds: Annotated[int, Field(ge=300, le=604_800)] = 3600
    discovery_interval_seconds: Annotated[int, Field(ge=300, le=604_800)] = 3600
    request_spacing_seconds: Annotated[float, Field(ge=1, le=60)] = 15.0
    auto_configure: bool = False
    held_eodhd_file: str = Field(
        default="/var/lib/trading-workspace/xstu/.eodhd-held-stocks", exclude=True
    )
    held_references_file: str = Field(
        default="/var/lib/trading-workspace/xstu/.eodhd-held-references", exclude=True
    )
    auto_configure_gettex: bool | None = None
    auto_configure_vontobel: bool | None = None
    auto_select_position_sources: bool = False
    auto_discover_issuer_routes: bool = False
    issuer_renderer_enabled: bool = False

    @property
    def held_eodhd_enabled(self) -> bool:
        """Local opt-in for stock catalog matching only, re-read each scan."""
        return self._marker_enabled(self.held_eodhd_file, b"held-stocks-v1\n")

    @property
    def held_references_enabled(self) -> bool:
        """Additional display-only permission. Callers must also check held_eodhd_enabled."""
        return self._marker_enabled(self.held_references_file, b"held-references-v1\n")

    @staticmethod
    def _marker_enabled(path: str, marker: bytes) -> bool:
        import os
        import stat

        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as handle:
                info = os.fstat(handle.fileno())
                return (
                    stat.S_ISREG(info.st_mode)
                    and info.st_nlink == 1
                    and not info.st_mode & 0o022
                    and info.st_size == len(marker)
                    and handle.read(len(marker) + 1) == marker
                )
        except (OSError, ValueError):
            return False

    @property
    def gettex_setup_enabled(self) -> bool:
        """An explicit gettex setting overrides the general discovery switch."""
        if self.auto_configure_gettex is None:
            return self.auto_configure
        return self.auto_configure_gettex

    @property
    def vontobel_setup_enabled(self) -> bool:
        """Keep legacy discovery unless Vontobel has an explicit override."""
        return (
            self.auto_configure
            if self.auto_configure_vontobel is None
            else self.auto_configure_vontobel
        )


class SparceroSettings(BaseModel):
    """Opt-in EU/UK post-trade valuation only (no subscription or BID rights).

    Deployments that seal Compose may use a private opt-in file in the existing
    read-only market-data mount. No new environment variable or mount is needed.
    """

    enabled: bool = False
    api_key: SecretStr | None = None
    key_file: str = "/var/lib/trading-workspace/xstu/.sparcero-api-key"
    timeout_seconds: Annotated[float, Field(gt=0, le=60)] = 20.0

    def resolve_key(self) -> SecretStr | None:
        import os
        import stat

        if self.enabled and self.api_key is not None:
            value = self.api_key.get_secret_value().strip()
            return SecretStr(value) if value else None
        # Creating this private file is the explicit opt-in in managed Linux.
        try:
            fd = os.open(self.key_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as handle:
                info = os.fstat(handle.fileno())
                if (
                    not stat.S_ISREG(info.st_mode)
                    or info.st_mode & 0o077
                    or info.st_uid != os.geteuid()
                    or info.st_size > 1024
                ):
                    return None
                value = handle.read(1025).decode("utf-8").strip()
                if not value or len(value) > 1024 or any(c.isspace() for c in value):
                    return None
                return SecretStr(value)
        except (OSError, UnicodeError):
            return None

    @property
    def configured(self) -> bool:
        return self.resolve_key() is not None


class LeewayCloseSettings(BaseModel):
    """Free delayed reference opt-in, using an owner-only private JSON file."""

    authorization_file: str = "/var/lib/trading-workspace/xstu/.leeway-close.json"
    timeout_seconds: Annotated[float, Field(gt=0, le=60)] = 15.0

    def resolve_key(self) -> SecretStr | None:
        import json
        import os
        import stat

        try:
            fd = os.open(self.authorization_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as handle:
                info = os.fstat(handle.fileno())
                if (
                    not stat.S_ISREG(info.st_mode)
                    or info.st_mode & 0o077
                    or info.st_uid != os.geteuid()
                    or info.st_size > 2048
                ):
                    return None
                data = json.loads(handle.read(2049).decode("utf-8"))
                if not isinstance(data, dict) or not all(
                    data.get(key) is True
                    for key in (
                        "free_derivatives_confirmed",
                        "private_automated_use_and_retention_confirmed",
                        "dedicated_no_paid_entitlement_or_credit_confirmed",
                    )
                ):
                    return None
                key = data.get("api_key")
                if (
                    not isinstance(key, str)
                    or not 1 <= len(key) <= 1024
                    or any(c.isspace() for c in key)
                ):
                    return None
                return SecretStr(key)
        except (OSError, UnicodeError, ValueError):
            return None

    @property
    def configured(self) -> bool:
        return self.resolve_key() is not None


class MarketDataSettings(BaseModel):
    """Settings for market-data infrastructure and providers."""

    sparcero: SparceroSettings = Field(default_factory=SparceroSettings)
    leeway_close: LeewayCloseSettings = Field(default_factory=LeewayCloseSettings)
    eodhd: EodhdSettings = Field(default_factory=EodhdSettings)
    vontobel_markets: VontobelMarketsSettings = Field(default_factory=VontobelMarketsSettings)
    jpmorgan: JPMorganSettings = Field(default_factory=JPMorganSettings)
    morganstanley: MorganStanleySettings = Field(default_factory=MorganStanleySettings)
    stuttgart_delayed: StuttgartDelayedSettings = Field(default_factory=StuttgartDelayedSettings)
    gettex_delayed: GettexDelayedSettings = Field(default_factory=GettexDelayedSettings)
    frankfurt: FrankfurtQuoteSettings = Field(default_factory=FrankfurtQuoteSettings)
    refresh: MarketDataRefreshSettings = Field(default_factory=MarketDataRefreshSettings)


class PositionMonitoringSettings(BaseModel):
    """Background scheduling and completed-price freshness settings."""

    enabled: bool = False
    # Central, explicit partial-scope activation; never the full confirmed baseline.
    hebeltrader_scope: Literal["DISABLED", "B04_B57_V1"] = "DISABLED"
    review_scope: Literal["DISABLED", "INDICATIVE_ENTRY_V1", "INDICATIVE_ENTRY_V2"] = "DISABLED"
    review_notifications_enabled: bool = False
    interval_seconds: Annotated[float, Field(ge=30, le=86_400)] = 900.0
    parallel_positions: Annotated[int, Field(ge=1, le=4)] = 4
    max_completed_price_age_days: Annotated[int, Field(ge=0, le=30)] = 4
    delivery_recovery_timeout_seconds: Annotated[int, Field(ge=30, le=3600)] = 300


class TelegramSettings(BaseModel):
    """Outbound-only Telegram delivery configuration."""

    enabled: bool = False
    base_url: str = "https://api.telegram.org"
    bot_token: SecretStr | None = None
    chat_id: str | None = None
    timeout_seconds: Annotated[float, Field(gt=0, le=60)] = 10.0
    max_attempts: Annotated[int, Field(ge=1, le=10)] = 3

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: str) -> str:
        from urllib.parse import urlparse

        normalized = value.rstrip("/")
        parsed = urlparse(normalized)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("Telegram base_url must be an absolute HTTPS URL")
        return normalized

    @field_validator("bot_token")
    @classmethod
    def normalize_bot_token(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None
        secret = value.get_secret_value().strip()
        return SecretStr(secret) if secret else None

    @field_validator("chat_id")
    @classmethod
    def normalize_chat_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class NotificationSettings(BaseModel):
    """Provider-neutral notification configuration."""

    telegram: TelegramSettings = Field(default_factory=TelegramSettings)


class Settings(BaseSettings):
    """Validated settings loaded from environment variables and optional .env files."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="TRADING_WORKSPACE_",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore",
        frozen=True,
    )

    application_name: str = "Trading Workspace API"
    environment: Environment = Environment.PRODUCTION
    debug: bool = False
    log_level: Annotated[str, Field(pattern=r"^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")] = "INFO"
    documentation_enabled: bool = False
    database_url: str = "postgresql+asyncpg://localhost/trading_workspace"
    database_echo: bool = False
    database_pool_size: Annotated[int, Field(ge=1, le=50)] = 5
    database_max_overflow: Annotated[int, Field(ge=0, le=100)] = 10
    database_pool_recycle_seconds: Annotated[int, Field(ge=30)] = 1800
    market_data: MarketDataSettings = Field(default_factory=MarketDataSettings)
    position_monitoring: PositionMonitoringSettings = Field(
        default_factory=PositionMonitoringSettings
    )
    notification: NotificationSettings = Field(default_factory=NotificationSettings)

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        from sqlalchemy.engine import make_url

        url = make_url(value)
        if url.drivername != "postgresql+asyncpg":
            raise ValueError("database_url must use postgresql+asyncpg")
        if not url.database:
            raise ValueError("database_url must include a database name")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide immutable settings instance."""
    return Settings()
