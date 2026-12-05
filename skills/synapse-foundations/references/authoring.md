# Build and inspect Paper Index

The included collection is a fictional paper-drawer catalogue. Each logical item has a stable ID. English and German editions share that ID and have their own title, body, slug and canonical URL. Start with `examples/paper-index/site.json`, then open `slots.json` to see eligibility and disclosure for the related-reading and house-promotion slots. Each body contains simple Markdown. The included fixture uses the reserved demonstration host `example.test`.

After building, open `en/make-a-drawer-card/index.html`. Follow the link to the publisher's blank drawer-card template. Compare the HTML with `manifests/v1/make-a-card.en.json` and its German counterpart. Both editions identify the same underlying tutorial. The public registry lists four directed relationships and eight editions.

To publish a collection you own, work on a copy, supply your controlled HTTPS origin, add original content and use an explicit publication state. Only deploy the generated output. Keep private authoring records outside the served directory. Even an ordinary file browser can follow the example's navigational links. External hosting, indexing and search ranking require separate evidence.

The source, slots, edition, registry and build-report contracts are shipped in `scripts/schemas/`. The builder writes a deterministic JSON report. Repeating an unchanged build yields the same public tree digest. A different existing output directory is protected from replacement.
