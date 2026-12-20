# PROMOMAP intelligence · separate private aggregate layer

The map describes inventory; it does not count readers. This is a deliberately small measurement contract with no collection code, cookies, beacons, log ingestion, redirects or user identifiers. Data is private. No automatic consent exemption follows from the absence of cookies. Any real collection/import requires a separate privacy, consent, data-retention, security, provider-terms and authorization review. Prefer already available minimized authorized aggregates over new collection. Raw IP addresses, user agents, cookie IDs, device fingerprints, order/customer IDs and detailed browsing histories must not enter this instrument.

## Immediately available (no visitor data)

Use native verified placements and a dated inventory of eligible editorial surfaces to measure live logical placements, localized coverage, available versus empty slots, sponsored attribute coverage, broken/stale targets, publication continuity and eligible versus paused candidates. Do not divide by all URLs if the eligible-page denominator is unknown. A map gives a count of rows and logical placements; an authoritative catalogue/page inventory and audit are necessary for broader rates. Never infer impressions from these counts.

## Optional measured evidence

`measurement.schema.json` describes one fixed reporting window and a private aggregate file bound to the exact SHA-256 of a retained public map snapshot. The reporting producer must verify, from the authorized release ledger, that each included placement was actually delivered under that identity during the stated half-open UTC window. If rotation changes it, use separate nonoverlapping windows and snapshots. Map hash and the producer's attestation are provenance checks, not independent proof of collection or consent.

| Measure | Definition and boundary |
|---|---|
| `impressions` | Measured qualified card exposures under a documented method, not page GETs, crawler reads or theoretical inventory. Exclude bots and test traffic under the approved method. |
| `clicks` | Qualified recorded commercial CTA activations from the stated placement and window; not every request to the destination. Repeat clicks can occur. |
| `attributed_orders` | Aggregate paid orders credited by an authorized documented attribution method, not all orders or a temporal coincidence. |
| `net_sales_minor` | Attributed net sales in integer minor currency units, under the stated refund/tax convention; never combine currencies silently. |
| `approved_commission_minor` | Confirmed affiliate commission from a provider report, separate from estimated commission and sales value. |

A count is null when missing, unmeasured, withheld, unsupported or not attributable; a real zero is accepted only from a measured source. A source may supply some measures but not others. Keep the reporting method, source, UTC window, map digest and revision. `data_class` must be `synthetic` or `approved_aggregate`; the latter is an imported assertion, not a privacy/legal verification. `basis=qualified_same_cohort` permits a descriptive click-events-per-100-impressions ratio for rows with both observed counters and a positive denominator. Other bases suppress ratios. This ratio can exceed 100 if repeated clicks are counted. It is not unique-person CTR, a causal estimate or a forecast. The example uses fictional numbers and is labelled synthetic in the output.

The reference reporter preserves nulls, exposes per-measure coverage and refuses duplicates, unknown IDs, mismatched snapshots, non-UTC windows, invalid counts and unexpected fields. It intentionally does not pool revenue or calculate conversion lift. Native receipts and data owner review must establish actual attribution, coverage, currency and method comparability before aggregate KPIs are compared. Do not join customer records or profile individuals.

## Future decision loop

Inventory audit -> approved publishing window -> optional aggregate import -> compare equivalent cohorts -> editorial decision -> new approved build. Rotation is based on approved semantic eligibility, not personal profiles. Use different observation windows when measuring changed products. An observed sales difference may reflect content, placement, time, audience or availability; do not infer that rotation caused it without an appropriate study. Static delivery stays functional even with no performance measurements.
