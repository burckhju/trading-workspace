# gettex delayed pre-trade schema probe

## Current implementation boundary — 29 November 2026

The checklist below records the original discovery requirements. It is not an
instruction to build a second adapter. Main
`f0cf1b3e2ad0f024eb14f67e53c959ac6218cfff` (published software tag `v1.5.56`)
already contains the
[gettex parser](../backend/app/providers/gettex_delayed/parser.py),
[adapter](../backend/app/providers/gettex_delayed/adapter.py),
[provider configuration](../backend/app/core/config/gettex.py) and the existing
[quote resolver integration](../backend/app/features/position_monitoring/service/quote_runtime.py).
The actual seven-field, headerless schema, MUND/MUNC identities, UTC window,
full gzip validation, per-ISIN failures, shared cache and backoff are covered by
[parser tests](../tests/unit/backend/providers/gettex_delayed/test_parser.py),
[adapter tests](../tests/unit/backend/providers/gettex_delayed/test_gettex_delayed_adapter.py)
and [retention regressions](../tests/unit/backend/features/market_data/test_gettex_retention_regression.py).

The [dated source qualification](reviews/ISSUER_QUOTE_QUALIFICATION_2026-10-30.md)
and [original listing-unit qualification](reviews/GETTEX_LISTING_UNIT_ORIGINALS_2026-11-25.md)
describe their respective evidence and limitations. They do not establish a
fresh quote for a specific current holding. Preserve existing source consent,
listing/mapping and current-unit owners; P01 qualification is a separate task.
Original market status remains unqualified for strict B58. This documentation
does not enable a source, import data or create a mapping.

The operator-provided installation receipt for v1.5.56 establishes installed
software and healthy services, not a new source qualification, historical
coverage, successful P01 mapping or B58 eligibility. The dated findings above
retain their original evidence scope; no new provider probe was performed here.

<a id="gettex-source-file-evidence"></a>
## Optional source-file evidence contract — prepared for v1.5.59

The existing parser/adapter and quote-history path carry optional
`source_file_evidence` from the same shared scan. This is diagnostic evidence;
it does not enable a provider, relax a price check or establish repaired supply.
The current work status and PC evidence remain solely in the
[Product Backlog](planning/PRODUCT_BACKLOG.md#naechster-schnitt).

| Field | Exact scope |
|---|---|
| `file_name`, `window_start`, `window_end` | The selected archive and its UTC filename window, not a quote timestamp |
| `sha256`, `byte_count` | The Gzip file bytes delivered by the existing client's `aiter_bytes()` after HTTP Content-Decoding; not decompressed CSV or raw HTTP wire bytes |
| `gzip_integrity_verified` | True only after the complete successful scan |
| `scan_completed_at` | The original scan completion instant, retained across cache hits |
| `requested_instrument_in_scan` | Whether the target was actually included in that scan request |
| `matching_candidate_rows` | The existing text-prefix-before-comma candidate rule, including later prefix matches after a per-instrument row error; not a new identity parser |
| `instrument_result` | `QUOTE_FOUND` or `NO_MATCHING_CANDIDATE` under that parser and target scope |

A zero candidate count is a bounded parser observation; it is not proof of
universal ISIN absence in arbitrary archive syntax. `QUOTE_FOUND` is not an
additional positive-Bid, V2, market-OPEN or strict B58 qualification. A complete
archive scan does not establish historical listing membership or current
tradability. Only the target's evidence is exposed, not other scan targets.

Legacy samples and errors without a completed successful scan have no source
file evidence. No historical file or hash is inferred. Cache hits preserve the
original archive facts and completion time, separately from sample capture and
quote receipt. The optional metadata passes through existing payload storage;
no schema migration, second scan or extra HTTP request is required. Existing
quote/cache/backoff/scheduler decisions, price and sample fingerprints and
consumer evaluation identity remain unchanged. The raw payload fingerprint may
change when its diagnostic payload changes; it is not a price fingerprint.

The existing history endpoint returns at most 50 product-wide individual samples,
with the first capture per route and five-minute UTC slot. Its `days` parameter
accepts 1 through 31 and defaults to 7. The specific cause read used `days=1`,
so its rolling 24-hour window is not a fixed endpoint limit. A passive read never
fetches a source file. Missing metadata stays unknown. The
[release preparation](releases/V1.5.59-GETTEX-FILE-PROVENANCE.md) separates
implementation qualification, publication and later PC application.

## Historical discovery checklist

The official gettex delayed pre-trade service publishes gzip-compressed CSV files for MUND and MUNC. Runtime integration must remain fail-closed until the deployment host has verified a real file header and exact instrument-identity fields.

Operational verification should capture, without persisting market data:

1. the latest MUND and MUNC filename;
2. the decompressed CSV header and delimiter;
3. the field carrying ISIN or another stable instrument identifier;
4. bid and ask price fields;
5. currency;
6. observation timestamp and its UTC semantics;
7. whether `DE000VH2LU21` occurs in either feed and under which MIC/listing identity.

Do not enable a parser based on guessed column names. The original adapter,
enum/configuration and delayed-source integration requirements have since been
implemented through the existing `WarrantListingQuoteProvider` owner. Further
work must qualify a concrete source/instrument/use case against those paths;
it must not repeat the historical implementation plan.
