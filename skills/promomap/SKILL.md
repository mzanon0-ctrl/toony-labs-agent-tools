---
name: promomap
description: Design, implement, audit and document a static-first website with clearly disclosed first-party promotions, semantic product relationships, sponsored links and privacy-preserving aggregate advertising reports. Use when building native house ads, a commercial placement registry, a PROMOMAP projection or a LEAN website without an external ad delivery network.
license: MIT
compatibility: Python 3.10+ with local file access. Live integration requires the publisher’s approved source, catalogue and publication workflow.
metadata:
  author: TOONY LABS
  version: "0.1.0"
---

# PROMOMAP

Give readers control over clearly labelled promotions. Respect consent and the publisher’s review process. Never hide advertising, invent a sponsorship or publish independently.

## Workflow

1. Establish the existing source of truth: public page IDs, canonical editions, article topics, product IDs, offer availability, existing disclosure and editorial relationships. Work with the existing site generator. Record the current revision and rollback point. If ownership, availability or relevance is not evidenced, hold the placement.
2. Separate ordinary navigation and editorial references from commercial placements. Label house promotions as such. A third-party affiliate or paid-sponsor relationship requires its own verified agreement, terms, destination, disclosure and reviewed extension of the contract; do not pretend it is a house product. A video link can be an editorial reference or a commercial CTA depending on purpose; preserve the actual commercial disclosure.
3. Keep a private candidate registry distinct from published state. An approval record must bind the page, slot, product, localized copy, eligible offer, renderer/source revision, window and rollback. Candidate IDs, plan membership and synthetic proofs grant no release authority. Default to OFF; suppress irrelevant, sensitive or unapproved cases. An expired candidate requires an actual removal release if already live.
4. Generate the native card into initial HTML. Place an `aside` with `id`, `data-promo-id` and `data-product-id` after sources (or an independently approved separated product-overview slot). Use native `details`/`summary`; keep visible advertising and publisher disclosure in its summary. At most one unique optional placement per page. Truthful purpose-led copy, keyboard access, no overlay, no focus trap, no injected script. Commercial anchors, including linked images, carry `rel="sponsored"`. Preserve ordinary editorial links, canonical metadata and sitemap. Do not inject a price or checkout credential.
5. Produce localized variants from canonical IDs and reviewed copy. Audit all generated paths, test mobile, keyboard, enlarged text, reduced motion, print and no-JS operation. Reconcile current offer and target URL without buying anything. Review human translation and screen-reader limits. Use the existing release gate; never infer permission from this skill.
6. After an approved native deployment, compare anonymous delivered HTML with the registry. Export only verified delivered placements into a public PROMOMAP (see `references/SPEC.md`). This is not a search engine sitemap. Do not publish private candidates, evidence, raw logs or measurement rows. Recheck on every release and removal; withhold an unreliable projection.
7. Use inventory intelligence immediately. For performance, import only appropriately authorized and minimized aggregate measurements. Report unknown as null. Do not count page requests, bot traffic or registry entries as human impressions. Separate aggregate views, clicks, sales and approved affiliate commissions; no inferred attribution from timing alone. Read `references/MEASUREMENT.md`. Do not add analytics, cookies, fingerprinting, redirects, pixels or identifiers by default.
8. Return actual changed paths, test results, map audit, live readback and rollback evidence. Clearly distinguish offline build, approved staging, deployed and measured. If publishing tools or authorization are absent, stop at a verifiable handoff.

## Offline reference commands

Run from the skill directory:

```sh
python -B scripts/promomap.py audit assets/demo/map.json assets/demo/observations.json
python -B scripts/promomap.py inventory assets/demo/map.json
python -B scripts/promomap.py measure assets/demo/map.json assets/demo/metrics.json
```

These are fictional fixtures only. The tool verifies supplied bytes and shape, not live permissions or real traffic. Reuse an existing native audit if it is more complete. Keep the public and private projections separate.
