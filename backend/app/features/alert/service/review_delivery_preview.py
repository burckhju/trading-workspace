"""A stored review-alert inventory, never a promise of future external delivery."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Literal

from app.features.alert.domain.models import AlertStatus, AlertType
from app.features.alert.service.read_models import AlertView, NotificationView
from app.features.notification.domain.models import NotificationChannel, NotificationStatus
from app.features.notification.service.hebeltrader_lifecycle import POSITION_REVIEW_ALERT_TYPES
from app.features.position_monitoring.domain.product_deadline_review import RULE_SCOPE

REVIEW_ALERT_TYPES = tuple(AlertType(value) for value in POSITION_REVIEW_ALERT_TYPES)
DESTINATION_KEY = "telegram_default"
SCHEMA_VERSION = "REVIEW_NOTIFICATION_PREVIEW_V1"
type ReviewFamily = Literal["ENTRY", "DEADLINE"]
FAMILIES: tuple[ReviewFamily, ...] = ("ENTRY", "DEADLINE")


@dataclass(frozen=True, slots=True)
class ReviewDeliveryAttemptPreview:
    status: str
    attempted_at: str
    completed_at: str | None
    retryable: bool
    error_code: str | None


@dataclass(frozen=True, slots=True)
class ReviewDeliveryItem:
    alert_id: str
    position_id: str
    trade_id: str
    family: ReviewFamily
    kind: str
    detected_at: str
    alert_status: str
    rule_version: str | None
    notification_id: str | None
    notification_status: str | None
    last_delivery: ReviewDeliveryAttemptPreview | None


@dataclass(frozen=True, slots=True)
class ReviewDeliverySummary:
    open_episodes: int
    without_notification: int
    pending: int
    delivered: int
    failed: int
    oldest_detected_at: str | None
    pending_terminal_alerts: int


@dataclass(frozen=True, slots=True)
class ReviewDeliveryPreview:
    fingerprint: str
    checked_at: str
    review_scope: str
    notifications_enabled: bool
    summary: ReviewDeliverySummary
    families: dict[ReviewFamily, ReviewDeliverySummary]
    items: tuple[ReviewDeliveryItem, ...]
    schema_version: str = SCHEMA_VERSION
    status: str = "PREVIEW_READY"
    scope: str = "PROCESS_LOCAL_ALL_WORKSPACES"
    read_only: bool = True
    message_sent: bool = False
    notes: tuple[str, ...] = (
        "STORED_ALERT_INVENTORY_NOT_CURRENT_DELIVERY_QUALIFICATION",
        "EXISTING_OPEN_EPISODES_AND_PENDING_NOTICES_MAY_BE_DELIVERED",
        "ENTRY_AND_DEADLINE_DATA_PROBLEMS_ARE_SEPARATE_NOTICES",
        "REGULAR_CYCLES_RECHECK_PREMISES_AND_MAY_CREATE_LATER_NOTICES",
        "TELEGRAM_PREFLIGHT_IS_NOT_DELIVERY_CONFIRMATION",
    )


def _notification(alert: AlertView) -> NotificationView | None:
    # The dispatcher scans every pending destination. Do not silently hide a
    # queued notice which this configured-default inventory cannot represent.
    if any(
        item.status is NotificationStatus.PENDING
        and (
            item.channel is not NotificationChannel.TELEGRAM
            or item.destination_key != DESTINATION_KEY
        )
        for item in alert.notifications
    ):
        raise ValueError("MONITORING_REVIEW_PREVIEW_UNEXPECTED_DESTINATION")
    matching = tuple(
        item
        for item in alert.notifications
        if item.channel is NotificationChannel.TELEGRAM and item.destination_key == DESTINATION_KEY
    )
    if len(matching) > 1:
        raise ValueError("MONITORING_REVIEW_PREVIEW_DUPLICATE_NOTIFICATION")
    return matching[0] if matching else None


def _item(alert: AlertView, notification: NotificationView | None) -> ReviewDeliveryItem:
    attempt = notification.last_delivery if notification else None
    context = alert.price_context or {}
    family: ReviewFamily = (
        "DEADLINE"
        if (
            alert.alert_type is AlertType.PRODUCT_DEADLINE_REVIEW
            or context.get("scope") == RULE_SCOPE
        )
        else "ENTRY"
    )
    return ReviewDeliveryItem(
        alert_id=str(alert.id),
        position_id=str(alert.position_id),
        trade_id=str(alert.trade_id),
        family=family,
        kind=alert.alert_type.value,
        detected_at=alert.detected_at.astimezone(UTC).isoformat(),
        alert_status=alert.status.value,
        rule_version=context.get("rule_version"),
        notification_id=str(notification.id) if notification else None,
        notification_status=notification.status.value if notification else None,
        last_delivery=(
            ReviewDeliveryAttemptPreview(
                attempt.status.value,
                attempt.attempted_at.isoformat(),
                attempt.completed_at.isoformat() if attempt.completed_at else None,
                attempt.retryable,
                attempt.error_code,
            )
            if attempt
            else None
        ),
    )


def _summary(items: tuple[ReviewDeliveryItem, ...]) -> ReviewDeliverySummary:
    opened = tuple(item for item in items if item.alert_status == AlertStatus.OPEN.value)
    return ReviewDeliverySummary(
        open_episodes=len(opened),
        without_notification=sum(item.notification_status is None for item in opened),
        pending=sum(item.notification_status == NotificationStatus.PENDING.value for item in items),
        delivered=sum(
            item.notification_status == NotificationStatus.DELIVERED.value for item in items
        ),
        failed=sum(item.notification_status == NotificationStatus.FAILED.value for item in items),
        oldest_detected_at=min((item.detected_at for item in opened), default=None),
        pending_terminal_alerts=sum(
            item.alert_status != AlertStatus.OPEN.value
            and item.notification_status == NotificationStatus.PENDING.value
            for item in items
        ),
    )


def build_review_delivery_preview(
    alerts: tuple[AlertView, ...],
    *,
    now: datetime,
    review_scope: str,
    notifications_enabled: bool,
) -> ReviewDeliveryPreview:
    """Bind stable stored facts; advancing read time alone does not invalidate a preview.

    Configuration and recipient drift are checked by the managed deployment
    transition. The fingerprint covers the stored alert/notification inventory,
    not a frozen market assessment or the eventual number of messages.
    """
    if now.utcoffset() is None or review_scope != "INDICATIVE_ENTRY_V2":
        raise ValueError("MONITORING_REVIEW_PREVIEW_SCOPE_INVALID")
    seen: set[str] = set()
    items: list[ReviewDeliveryItem] = []
    facts: list[dict[str, object]] = []
    for alert in sorted(alerts, key=lambda value: str(value.id)):
        if alert.alert_type not in REVIEW_ALERT_TYPES or alert.detected_at.utcoffset() is None:
            raise ValueError("MONITORING_REVIEW_PREVIEW_ALERT_INVALID")
        if str(alert.id) in seen:
            raise ValueError("MONITORING_REVIEW_PREVIEW_DUPLICATE_ALERT")
        seen.add(str(alert.id))
        notification = _notification(alert)
        if alert.status is not AlertStatus.OPEN and (
            notification is None or notification.status is not NotificationStatus.PENDING
        ):
            continue
        item = _item(alert, notification)
        items.append(item)
        facts.append(
            {
                "item": asdict(item),
                "context": alert.price_context,
                "reason": alert.reason,
                "observed_value": str(alert.observed_value),
                "threshold_value": str(alert.threshold_value),
                "market_data_observed_at": (
                    alert.market_data_observed_at.isoformat()
                    if alert.market_data_observed_at
                    else None
                ),
            }
        )
    payload = {"schema_version": SCHEMA_VERSION, "review_scope": review_scope, "facts": facts}
    fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    stored = tuple(items)
    return ReviewDeliveryPreview(
        fingerprint=fingerprint,
        checked_at=now.isoformat(),
        review_scope=review_scope,
        notifications_enabled=notifications_enabled,
        summary=_summary(stored),
        families={
            family: _summary(tuple(item for item in stored if item.family == family))
            for family in FAMILIES
        },
        items=stored,
    )
