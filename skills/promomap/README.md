# PROMOMAP
**Version 0.1.0 · [MIT](LICENSE) · [Component notices](NOTICE.md)**

Use the same language, product and slot identities to compare your disclosed house promotions with saved HTML. PROMOMAP reads local files. It cannot change a page, grant permission, measure a visitor or publish a map.

From this directory, with Python 3.10 or later, run the following commands.

```sh
python3 -I -B scripts/promomap.py audit assets/demo/map.json assets/demo/observations.json
python3 -I -B scripts/promomap.py inventory assets/demo/map.json
python3 -I -B scripts/promomap.py measure assets/demo/map.json assets/demo/metrics.json
python3 -I -B -m unittest discover -s tests -v
```

The first command compares the map with two HTML files in English and German. Expect two passes. Review any reported mismatch before publishing. The audit returns exit code 2 on failure. Inventory groups the same fictional placements by identity. Measurement reports only supported aggregate comparisons and keeps missing values unknown. The sample links use reserved example hosts. The measurement fixture is synthetic. Use only separately authorized aggregates with the exact delivered map hash and reporting window.

Open the [English](assets/demo/en.html) or [German](assets/demo/de.html) file locally to try the disclosure control. Use Tab to focus the summary and Space to collapse or expand the offer. The advertising label stays visible.

The [skill](SKILL.md) explains how to work with an existing publisher. See the [map contract](references/SPEC.md) and [measurement boundary](references/MEASUREMENT.md). This custom map has no search ranking effect established by these checks. Layout, evidence provenance, source ownership, eligibility and native release checks remain the publisher's responsibility.
