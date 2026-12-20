# PROMOMAP · semantic and HTML contract v1 (reference profile)

Keep the sitemap, editorial graph, private commercial registry, public placement map and private measurements separate. This generic profile retains the existing SYNAPSE field names and housePromotion relation. The native publisher adds its own allowed origins, eligible products, localized paths, source/renderer proof and policy. Do not create a second production selector.

## Stable identity

The tuple `(promo_id, page_id, slot, product_id, locale)` identifies a localized delivery. A snapshot has at most one placement per `(page_id, locale)`, and every localized delivery of one page uses the same slot, product and promo ID. A changed promotion selection requires a new snapshot revision. The authoritative catalogue supplies exact destination URLs; no guessing a slug. `placement_url` names the canonical page and fragment of its visible slot. No private records in the public map. The schema tag is `synapse.promomap/1`; `verified_at` is the actual UTC verification time, not a future schedule. Ordinary product navigation, sources and editorial cross-references are not automatically promotions.

- `slot_article_post_sources`: one optional promotion after all primary sources and before further reading; no interruptions of evidence, film players or transcripts.
- `slot_product_related_promo`: a separately approved related-product placement, not self-promotion or the ordinary catalogue, never inside checkout.
- `housePromotion`: a promotion for a publisher-owned offer, clearly labelled. Affiliate and direct sponsor relationships are possible future distinct relation types, not accepted by this v1 profile. Before extending the contract, record actual merchant or sponsor relationship, allowed destination, compensation/disclosure terms, rights and separate approvals. Do not put an affiliate link into a housePromotion record.

The registry can store eligibility, documented rationale and release history privately. The public map is a projection of actual delivered cards only. A draft map is not evidence that a site was deployed. The offline auditor requires a supplied HTML observation for every row, explicit canonical catalogue mapping, approved labels, allowed origins and exact content hashes. Native post-deploy verification and release authorization remain outside the reference tool.

## Presentation

```html
<aside id="slot_article_post_sources" data-promo-id="promo-example-001" data-product-id="tool-001" aria-label="Advertisement">
  <details open>
    <summary><span>Advertisement</span> · <span>From our own shop</span></summary>
    <p>Check which source supports a claim.</p>
    <a href="https://shop.example/en/products/source-auditor/" rel="sponsored">Explore the tool</a>
  </details>
</aside>
```

The actual example in `assets/demo/` includes the hide/show treatment. Native disclosure controls must be tested with actual keyboard and assistive technology. Keep the card and its label readable when collapsed; no deceptive click-to-reveal, auto-reopening, overlay or tracking. A static crawler check is not a browser accessibility certification. Native link markup and human-readable disclosure are complementary.

## Search and outbound links

Google documents `sponsored` for advertising links, and accepts legitimate disclosure/accordion UI. The publisher marks all commercial anchors, including linked artwork, with `rel="sponsored"`. An ordinary editorial link stays ordinary. Keep independently crawlable normal navigation, canonicals and XML sitemaps: sponsored links do not promise link credit or indexing. Do not submit the map as a sitemap, make hidden crawler-only cards or produce link farm pages. A well-structured website is useful even if no sale occurs.

Suggested endpoint: `/discovery/v1/promo/index.json`, separate from XML sitemap, ads.txt and editorial graph. Publish it only after verifying actual delivered placements and through the approved release workflow. It is not a standardized Google advertising or indexing protocol. Reconcile every publication, pause, removal and rotation. No private approval, event or revenue data in this endpoint.

## References

- https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links
- https://developers.google.com/search/docs/essentials/spam-policies
- https://agentskills.io/specification
