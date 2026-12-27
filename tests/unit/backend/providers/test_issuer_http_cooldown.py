from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest

from app.providers.issuer_pages import DiscoveryDeferred, IssuerHttpError, IssuerPageClient


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status,header,delay",
    [(401, "", 3600), (403, "invalid", 3600), (429, "7200", 7200), (503, "60", 3600)],
)
async def test_http_failure_pauses_other_products_and_resumes_after_deadline(status, header, delay):
    now = 0.0
    calls = []

    def respond(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(status, headers={"Retry-After": header})
        return httpx.Response(404)

    client = IssuerPageClient(
        client_factory=lambda **kw: httpx.AsyncClient(transport=httpx.MockTransport(respond), **kw),
        timer=lambda: now,
        renderer_enabled=True,
    )
    with pytest.raises(IssuerHttpError) as failure:
        await client.fetch("JPMORGAN", "DE000BASF111")
    assert failure.value.reason == f"ISSUER_PAGE_HTTP_{status}"
    now = delay - 1
    with pytest.raises(DiscoveryDeferred) as wait:
        await client.fetch("JPMORGAN", "DE0007164600")
    assert wait.value.retry_after_seconds == 1
    assert wait.value.cause_reason == f"ISSUER_PAGE_HTTP_{status}"
    assert len(calls) == 1
    now = delay
    with pytest.raises(ValueError, match="ISSUER_PAGE_HTTP_404"):
        await client.fetch("JPMORGAN", "DE0007164600")
    assert len(calls) == 2


def test_http_date_extends_but_never_shortens_normal_cooldown():
    later = format_datetime(datetime.now(UTC) + timedelta(hours=2), usegmt=True)
    assert 7100 < IssuerHttpError(429, later).retry_after_seconds <= 7200
    assert IssuerHttpError(429, "0").retry_after_seconds == 3600
