# Trade capture, cancellation and execution dates

## Scope

There may be **at most one non-cancelled open trade per workspace and warrant identity**
(`product_id`, not the underlying ticker, venue symbol or listing). While it is open,
a new initial purchase from a selection, external capture or the existing learning
handoff fails with `409 OPEN_TRADE_EXISTS`. The purchase form links to the existing
trade; further real purchases are explicitly recorded in **Nachkauf erfassen** there.
No request is automatically converted into a subsequent purchase. An explicitly
rejected direct external BUY can transfer its unbooked inputs via **Eingaben zum
Nachkauf mitnehmen**: the UI re-reads the exact open trade and product, preserves
quantity, decimal price, confirmed time precision and any explicitly stated currency
and note, and opens the existing trade's editable additional-purchase form. Only
an opaque one-use token is in the route state; no extra persistent booking draft is
created. Missing, mismatched or expired context cannot populate another trade.
Document-derived currency is resolved again in the existing trade context, never
converted into a user declaration. The user must check the existing bookings and
explicitly save; the original rejected initial request is not replayed as a new
execution. The additional endpoint has its own idempotency scope. Ordinary navigation
away still protects dirty inputs. After a full sale or cancellation, a deliberately
new capture may open a new trade.

The initial guard takes `FOR NO KEY UPDATE` on the workspace's warrant row.
This lock serializes creators but is compatible with foreign-key `KEY SHARE` locks
already acquired by concurrent raw trade inserts; `FOR UPDATE` would deadlock on
those lock upgrades. A database trigger also protects
new/reopened positions and serializes concurrent writes under the application's
PostgreSQL default READ COMMITTED isolation. Trade mutations lock their parent trade,
so sale, correction, additional purchase and cancellation cannot overwrite one another.
Migration `20260912_0036` does not repair existing duplicates automatically and does not
contain user IDs or change any existing economic record. Legacy open duplicates remain
visible until an operator explicitly cancels the incorrect entry. A partial unique
index could not safely be installed over those existing duplicates; the trigger guards
new/reopened positions without destroying the old facts.

## Retry protection

The four purchase/sale endpoints accept an optional `request_id` UUID. The first-party
forms reuse the ID for an unchanged submission after a lost response (session storage
per tab, in-memory fallback) and disable simultaneous submissions. The server stores a
workspace-scoped key and semantic payload fingerprint with the execution, takes a
transaction-scoped advisory lock, and returns the same execution/trade identity on a
retry. The returned position reflects its current projection, not an old cached balance.
Different data under a reused key fail with `409 CAPTURE_KEY_CONFLICT`. Cancelled
captures cannot be resurrected through replay. Successful UI captures clear the pending
key; an explicitly submitted real subsequent purchase can then use a new key.

Older API clients without a key remain compatible, but do not acquire retry protection
for additional purchases or sales. They must send `request_id` plus an explicit execution
date/time to obtain it. The one-open-trade rule applies regardless. Separate tabs with
new keys are distinct commands: additional purchases must not be deduplicated solely
by equal amount/price, since two genuine executions can be identical. No broker order
is sent by these recording endpoints.

## Execution date is not recording date

Purchase, additional purchase and sale forms have a required editable calendar date,
initially today in the browser's timezone, and an optional known time. Future executions
are rejected. The server always generates the real `recorded_at`; it is never changed
to match an economic date.

- Known time: send an aware `executed_at` timestamp.
  The first-party purchase, additional purchase and sale forms reject a repeated
  local clock time during a timezone rollback before sending any capture request.
  They do not silently choose the earlier/later offset or remove the entered time.
  Verify the actual execution; when the exact instant is unknown, explicitly clear
  the optional clock field to record only the confirmed date. Unique known times
  and API timestamps with an explicit offset remain supported. Existing records
  are not changed by this validation.
- Unknown time: send `executed_on` plus an IANA `execution_timezone`. The calendar date
  and timezone are retained. An internal UTC midnight anchor supports the existing
  projection contract; it is **not evidence of a midnight execution**. Timeline and
  trade views show the date and disclose the unknown time. Position opening/closing
  date precision is retained as `opened_on` / `closed_on`.
- Do not supply both representations or a timezone without a date. Naive timestamps
  are rejected. Keyed captures require explicit time data for stable retries.
- Existing records are not relabelled or backdated automatically. The existing
  execution-correction endpoint accepts either representation and adds an immutable
  superseding record; the old recording and execution date remain in the timeline.

Date-only events use their internal day anchors and recording order for deterministic
same-day ordering. Mixed precise/date-only histories can be ambiguous; projection
rejects sequences that would sell before a purchase, oversell, or reopen a closed
trade. Do not invent a time to resolve an ambiguous execution sequence. Minor units,
FX, broker settlement date and automatic historical date inference are outside scope.

## Explicit cancellation, not a fabricated sale

`GET /api/v1/trade-position/trades/{id}/cancellation` returns a read-only preview with
trade/product identities, original amounts and executions, possible retained duplicate
IDs, blockers and a state fingerprint. Reading this endpoint changes no economic facts.

`POST /api/v1/trade-position/trades/{id}/cancel` requires:

```json
{
  "expected_product_id": "<verified product UUID>",
  "expected_state_token": "<exact preview token>",
  "reason": "versehentlich doppelt erfasst",
  "duplicate_of_trade_id": "<optional retained same-product open trade UUID>",
  "confirmed": true
}
```

The browser shows **Stornierung prüfen**, then requires a reason and explicit
confirmation of that exact trade. A stale preview fails closed. No other trade is
modified; the optional duplicate link is verified and locked along with the target.
Only a purchase-only open entry without dependent sales, post-trade reviews or learning
records can be cancelled. In-progress notification delivery must finish before retry.
The API does not offer an unsafe force switch or deletion.

The transaction writes cancellation metadata and one audit event, resolves open alerts
and disables pending notifications. Original BUYs, position quantities/costs, notes and
provenance are retained. Cancelled trades are excluded from depot active/closed actions,
position totals, valuation and monitoring subjects. Historical position reads still
contain the original numerical facts and explicitly return `is_cancelled=true`; they
are not actual holdings. A cancellation is not a full exit and cannot start FT-011.
New economic/monitoring facts and notification delivery for a cancelled trade are
blocked; the existing timeline adds an explicit cancellation entry, not a SELL.
An exact repeated cancellation returns the existing state without another audit entry.
Failure while auditing rolls back all cancellation and derived-state changes.

This follows the application's existing trusted-local-user boundary. Actor headers
provide audit attribution, **not authentication or role-based access control**. Do not
expose the unprotected administrative API to an untrusted network. No credentials,
subscription, notification send, live user mutation or broker action is part of the
migration or regression tests.

## Deployment and verification

Back up the local database, fast-forward the checkout, and run `bash scripts/start-linux.sh`.
This existing helper builds images, applies migrations and preserves an existing
Frankfurt overlay. Verify `python -m alembic current` in the new backend container shows
`20260912_0036` (or a later revision). Do not use `alembic stamp` or remove volumes.
A downgrade refuses to remove cancellation support while cancelled trades exist;
otherwise old software would reinterpret their historical positions as holdings.
Downgrading removes new date precision and request metadata: restore a verified backup
rather than treating downgrade as lossless.

Only after deployment, inspect the intended erroneous trade and its retained counterpart
in the new preview, then explicitly cancel the erroneous ID. Verify cancellation flags,
BUY-only historical executions, absence from active positions, and unchanged retained
trade. No per-user data is modified by installing this feature.

## Validation

Backend regression cases cover real disposable PostgreSQL migrations including legacy
duplicates, same-key concurrent retries, conflicting keys, simultaneous distinct first
purchases, raw database trigger enforcement, cancellation fingerprint/product checks,
sale blockers, audit rollback, suppressed notifications, monitoring exclusion and
immutable date corrections. Frontend tests cover preview/confirmation/dismissal, failed
response retries and calendar date inputs. A real browser-to-database workflow runs only
with `TRADE_E2E_WRITES_ALLOWED=1` on the disposable CI stack. Do not enable that test on a
user database. All existing Backend, image, Frontend and End-to-End gates remain required.

## Correct existing purchase and sale dates in the browser

PR #195 added dates to **new** captures, but did not expose the existing execution
correction endpoint in the frontend. The **Kauf- und Verkaufsdaten** section in
Trade Management now lists each effective BUY/SELL, including additional purchases,
with its execution date and separate recording timestamp. It appears before the
monitoring panels and works for open and closed trades. Cancelled trades remain
read-only. Product master-data creation dates are not purchase dates.

Select **Kaufdatum korrigieren** or **Verkaufsdatum korrigieren** on the exact booking,
change its confirmed date, review the timezone/clock precision and explicitly confirm
**Datumsänderung speichern**. The value is initialized from the saved execution, not
from today. Each correction references that execution ID and sends its unchanged side,
quantity and decimal price to the existing corrections API. It does not call a purchase
or sale endpoint. An invalid chronology or a concurrently superseded execution is
rejected; the UI reloads the effective history before offering another attempt.

A formerly known clock time is retained by default, including fractional seconds.
For precise timestamps the displayed calendar date/time is in the browser timezone.
Moving to a DST gap or repeated clock time is rejected instead of guessing an offset.
Uncheck **Bisherige Uhrzeit beibehalten** only when the corrected record has a confirmed
date but no known clock time. Existing date-only entries retain their original IANA
zone and never acquire a fabricated time.

Original executions and their original recording timestamps remain in Trade Timeline;
the superseding correction receives the current recording timestamp. The position is
recomputed, so changing the chronological order of trades can also change the derived
cost basis or P/L. Quantities/prices are not editable through this date-only correction
form. Later projections must be reviewed rather than manually changing database dates.

No migration, automatic backdating, per-user data change or change to the one-open-trade
rule is included in this UI follow-up. Deploy the new frontend/backend build normally;
`20260912_0036` remains the required backend schema. The regression browser test covers
an actual UI BUY-date correction, a backdated full sale through the sale form, a SELL-date
correction after closure, reload persistence and unchanged original execution history.

## Trade Management: one URL, one transaction context

`trade_id` in the current URL owns the page's complete trade context. Changing it
through the lookup, an application link or browser back/forward discards the old
position, management data and unsent form drafts before the new reads complete.
If any required read fails, no previous trade's capture/management controls remain
visible. **Laden** can retry that same failed context without a write. Navigating
to a section anchor within the same trade does not reset its draft.

An obsolete read cannot replace the current trade. An already submitted action
continues to refer only to its original trade; navigation neither cancels a real
execution nor replays it for the new trade. Its late completion cannot update the
new page or redirect it into the old trade's post-trade observation. Existing
request identities, execution dates, corrections and backend guards are unchanged.

Read-only check after separately approved deployment: open one known trade, then
another through the existing lookup/navigation, and use browser back/forward.
Check exact product identity, quantity and dates each time. Do not save or submit
a transaction for this check. Failed-read and pending-write scenarios are covered
by synthetic component tests and the disposable-stack browser regression; do not
interrupt the production provider or create test bookings in the real depot.

## Explicit execution currency and realized results — 2026-10-17

Historical V1.5.9 behavior. The 2026-10-20 section below supersedes its repeated
currency-entry and checkbox requirements.

For an actual purchase, additional purchase, sale or execution-date correction,
the existing capture form now has **Tatsächliche Ausführungswährung**. Enter the
currency of the actual per-unit price, optionally describe the source, and check
the explicit confirmation. A code entered without confirmation remains unknown.
No currency is inferred from product listings, the report filter or location.
An economic correction starts with its own unconfirmed declaration.

For an existing booking, open **Kauf- und Verkaufsdaten**, then
**Währung prüfen / bestätigen** on that exact booking. Read its current provenance,
enter and explicitly confirm the actual currency, then choose
**Währungsbestätigung speichern**. To correct a declaration, load its current
history and choose **Währungsbestätigung ersetzen**. A concurrent change requires
reloading and reviewing the current confirmation; an uncertain network response
can repeat the same unchanged request identity. The old declaration remains in
the history. A cancelled trade does not accept new confirmations.

The API accepts the same optional `currency_confirmation` object on every existing
actual capture path, including own EXTERNAL purchases and the Learning
`execute-as-trade` handoff. Missing declaration remains compatible and unknown.
The latter command now commits trade, BUY, optional declaration, link and completed
idempotency receipt together. Its previously reproducible first-201/replay-409
transaction defect is qualified in the
[delivery record](implementation/PERIOD_REALIZED_GROSS_REPORT_QUALIFICATION.md).

**Realisierte Ergebnisse** opens the new period view. Choose inclusive from/to
dates, report currency and report timezone, then **Bericht lesen**. Each usable
SELL opens **Quellen und Berechnung** with the complete previous BUY/SELL history,
average cost, remaining costs, exact identifiers and currency confirmations.
Table pages use the same complete answer and do not change its total. A newly
read corrected source state replaces the whole answer and is visibly marked.

The view distinguishes no relevant sales, measured zero, known subtotal with
remaining gaps and no computable amount. A sale requires currency evidence for
its own price and all purchase components of the applicable cost basis. Known
other currencies and definitely outside-period sales are visible exclusions.
Date-only retains its actual stored date and zone; a timezone overlap can remain
ambiguous. Brutto means before fees, commissions and taxes. No quote retrieval or
learning completion is needed.

This extension requires additive schema `20261017_0047` after deployment is
separately authorized; older schema statements above are historical section
context. No old execution is automatically confirmed. Downgrade with stored
confirmations is refused to protect provenance. The user instruction authorizes
implementation and isolated synthetic qualification, not a production migration,
real booking, provider call, release or PC update.

## Reuse purchase currency — 2026-10-20

Enter the actual purchase price currency once with the purchase. Saving the
actual BUY also saves the entered currency; there is no additional currency
checkbox. A nonempty invalid currency code is an error, not a silently omitted
input. A blank initial currency still means no recorded evidence.

For sales and additional purchases, the owner reuses the complete preceding
effective BUY currency when it is known and uniform. There is no normal currency
re-entry. **Abweichende Währung angeben** opens the optional explicit exception.
A same-side execution-date/price correction reuses the exact confirmed predecessor
when available. The existing correction confirmation remains necessary for the
date change itself. No product listing, plan currency or report filter is used as
execution evidence.

The booking history and **Quellen und Berechnung** show whether the currency was
entered directly or reused, with its exact purchase/execution and confirmation
IDs. Direct conflicting declarations remain visible. A missing purchase source
or mixed cost basis remains unresolved; there is no automatic FX conversion.
Existing sales can become usable from an already confirmed purchase without any
new sale confirmation or change to their execution records.

If an older purchase has no recorded execution-currency evidence, confirm that
purchase once through **Kauf- und Verkaufsdaten**. This can qualify later
same-currency purchases and sales. Do not repeatedly confirm every sale. The
application cannot restore a code that an earlier form never sent or stored.
The existing explicit confirmation/replacement command, pinned predecessor,
retry identity and fresh history read remain in use.

This amendment is defined in
[ADR-S10-008](decisions/ADR-S10-008-EXECUTION-CURRENCY-AND-PERIOD-REALIZED-GROSS.md)
and [its qualification record](implementation/EXECUTION_CURRENCY_REUSE_QUALIFICATION.md).
Report definition `realized-gross-sell-v2` exposes the changed currency rule;
calculation, periods and read consistency are unchanged. There is no new migration
above `20261017_0047`, no backfill and no report-generated confirmation.

## Show existing currency evidence before capture — UX1-A, 2026-10-31

Initial-purchase, additional-purchase and sale forms now read the existing owner's
currency resolution for the exact entered execution date/time before saving. A
known currency is shown with its existing source label; the source reference,
recording time, validity interval and technical evidence remain expandable under
**Verwendete Währungsherkunft**. No currency code is copied into the manual
confirmation draft. An explicitly entered exception keeps precedence, including
when an asynchronous answer arrives after the user starts typing.

Two side-effect-free endpoints return the existing `ExecutionCurrencyResolutionResponse`:

```text
GET /api/v1/trade-position/products/{product_id}/execution-currency-preview
GET /api/v1/trade-position/trades/{trade_id}/execution-currency-preview
```

Both require `side` and either `executed_at` with an offset or the pair
`executed_on` / `execution_timezone`. The product endpoint accepts only `BUY`.
No price, quantity, request identity or currency declaration is accepted by these
reads. The existing read-only Repeatable-Read boundary, workspace ownership,
complete bounded facts and unchanged historical resolver are reused. Product
preview cannot borrow another trade's execution documents. Current quotation
currency, market price, reporting EUR and plan assumptions remain inadmissible
as historical execution evidence.

Unknown or conflicting results explain the missing source beside the currency
input. A failed preview offers a read-only retry and retains the manual draft.
Date/product/trade changes invalidate earlier answers; successful source readback
also refreshes the preview without resetting quantity, price or manual currency.
The normal capture independently resolves the committed source state again.
The preview is a read snapshot, not a frozen promise or a currency confirmation.

The initial BUY can therefore omit a redundant currency entry when an already
reviewed historical source covers its actual execution interval. Reuse from
previously confirmed BUYs for additional purchases and sales was already present;
UX1-A makes the concrete result visible before capture. Quantity, actual price,
date/time precision, explicit save, correction and cancellation contracts remain
unchanged. No migration, backfill, provider activation or automatic booking is
introduced. [Field inventory and qualification](implementation/UX1_INPUT_REUSE_QUALIFICATION.md).

## Public initial-purchase preview boundary — UX1 review, 2026-11-01

The integrated [UX coordination contract](coordination/UX_SHARED_CONTRACTS.md#öffentliche-grenze-für-die-erstkaufvorschau)
defines a narrow public Trade UI adapter for ProductSelection. The consumer imports
`InitialPurchaseCurrencyPreview` from `features/trade`, whose public entry point
exports only that adapter and `InitialPurchaseCurrencyPreviewProps`.

The adapter accepts `productId`, `date`, `time`, the existing controlled currency
draft (`value` / `onChange`, with `code` and `note`), and optional `disabled`.
It explicitly delegates to the existing internal preview with
`context={{ productId, side: 'BUY' }}`. Side, trade identity, quantity, price,
read/write callbacks and resolved financial facts are not public adapter inputs.
Additional runtime properties are not forwarded. The existing draft type is reused;
no second resolution, currency enum, form store or read owner is introduced.

ProductSelection still owns the selected product, purchase draft and explicit
capture action. Trade still owns the read, abort/retry handling, historical source
display and stale-response protection. A successful read does not call `onChange`,
create a currency confirmation or capture a purchase. Manual currency and note remain
controlled, including after failed reads, retries and late responses.

The public tests verify the exact export/prop boundary, fixed BUY context, absence
of read-driven draft/capture writes, busy state, A→B→A with late success/failure,
read-only retry and unmount. The existing ProductSelection integration test continues
to prove an explicit initial BUY without an automatically generated
`currency_confirmation`; the existing synthetic PostgreSQL/browser journey covers
initial BUY, additional BUY and partial SELL. The backend preview DTOs, routes,
historical resolver, correction/cancellation and command contracts are unchanged
by this adapter revision. See the [dated technical review](implementation/UX1_INPUT_REUSE_QUALIFICATION.md#fachregelprüfung-und-öffentliche-erstkaufgrenze--01112026)
for executed evidence and the separate UX2 integration boundary. Automated contract
qualification is not a human acceptance or release approval.
