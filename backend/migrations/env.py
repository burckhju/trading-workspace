"""Alembic migration environment."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.config import get_settings
from app.database import Base
from app.features.alert.persistence import models as alert_models  # noqa: F401
from app.features.analysis.persistence import models as analysis_models  # noqa: F401
from app.features.candidate.persistence import models as candidate_models  # noqa: F401
from app.features.learning.persistence import (
    bulk_import_models as learning_bulk_import_models,  # noqa: F401
)
from app.features.learning.persistence import models as learning_models  # noqa: F401
from app.features.market.persistence import chart_watchlist as chart_watchlist_models  # noqa: F401
from app.features.market.persistence import currency_catalog as currency_models  # noqa: F401
from app.features.market.persistence import models as market_models  # noqa: F401
from app.features.market.persistence import top_down_models as market_top_down_models  # noqa: F401
from app.features.market_data.persistence import (
    instruments as market_data_instrument_models,  # noqa: F401
)
from app.features.market_data.persistence import models as market_data_models  # noqa: F401
from app.features.market_data.persistence import (
    review_calendars as review_calendar_models,  # noqa: F401
)
from app.features.market_data.persistence import (
    session_evidence as session_evidence_models,  # noqa: F401
)
from app.features.model.persistence import models as model_governance_models  # noqa: F401
from app.features.notification.persistence import models as notification_models  # noqa: F401
from app.features.position_monitoring.persistence import (
    hebeltrader_loss as hebeltrader_loss_models,  # noqa: F401
)
from app.features.position_monitoring.persistence import (
    hebeltrader_targets as hebeltrader_target_models,  # noqa: F401
)
from app.features.position_monitoring.persistence import (
    indicative_entry as indicative_entry_models,  # noqa: F401
)
from app.features.position_monitoring.persistence import (
    models as position_monitoring_models,  # noqa: F401
)
from app.features.product.persistence import models as product_models  # noqa: F401
from app.features.product.persistence import onboarding as product_onboarding_models  # noqa: F401
from app.features.product.persistence import (
    deadline_choice as product_deadline_choice_models,
)  # noqa: F401
from app.features.position_monitoring.persistence import (
    product_deadline_review as product_deadline_models,
)  # noqa: F401
from app.features.product.persistence import (
    listing_unit_evidence as product_listing_unit_models,  # noqa: F401
)
from app.features.product.persistence import (
    price_scale_evidence as product_price_scale_models,  # noqa: F401
)
from app.features.product.persistence import (
    review_evidence as product_review_models,  # noqa: F401
)
from app.features.product_selection.persistence import (
    models as product_selection_models,  # noqa: F401
)
from app.features.scanner import persistence as scanner_models  # noqa: F401
from app.features.trade_plan.persistence import models as trade_plan_models  # noqa: F401
from app.features.trade_position.persistence import (
    currency_evidence as currency_evidence_models,  # noqa: F401
)
from app.features.trade_position.persistence import (
    currency_models as execution_currency_models,  # noqa: F401
)
from app.features.trade_position.persistence import (
    hebeltrader_evidence as hebeltrader_evidence_models,  # noqa: F401
)
from app.features.trade_position.persistence import models as trade_position_models  # noqa: F401
from app.features.user_preferences.persistence import models as user_preference_models  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    import asyncio

    asyncio.run(run_migrations_online())
