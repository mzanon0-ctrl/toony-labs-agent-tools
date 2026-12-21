# TOONY LABS agent tools

Choose an existing capability, build an agent-readable website or check that a disclosed promotion matches its saved HTML. All eight tools work offline. Each directory is a portable Agent Skill. Bring a local Python interpreter and a host that can run a process when you want to execute the examples.

| Skill | First result | Version |
| --- | --- | --- |
| [GRÅFANE RADAR](skills/grafane-radar/SKILL.md) | Check whether a local EPUB inspector already satisfies an editor's acceptance criteria | 0.1.0 |
| [SYNAPSE Foundations](skills/synapse-foundations/SKILL.md) | Generate and open a bilingual website with eight edition manifests | 1.0.0 |
| [PROMOMAP](skills/promomap/README.md) | Check disclosures, product links and placement identities on two saved pages | 0.1.0 |
| [SCM Preflight](skills/scm-preflight/README.md) | Check a proposed text release against occupied slots and unresolved reservations. | 0.1.0 |
| [Channel Clock](skills/channel-clock/README.md) | Check local-day limits, repeated media and real elapsed time across clock changes. | 0.1.0 |
| [Channel Catalogue](skills/channel-catalogue/README.md) | Reconcile repeated feed rows against direct IDs and find incomplete translations. | 0.1.0 |
| [DIALwheel](skills/dialwheel/README.md) | Verify four approved topic roles, localized labels and aggregate hashtag spellings. | 0.1.0 |
| [MOSAIK](skills/mosaik/README.md) | Check a nine-panel grid and prepare an ordered private plan or hold the entire group. | 0.1.0 |

Use the [editorial installation and permissions guide](qualification/EDITORIAL.md) for a single verified copy. No sign-in or API grant is used by these local checks.

## Try a pinned checkout

Use the Git commit identified by the release you intend to run. From the repository root, run the commands below. Select a fresh destination outside the checkout for the generated site.

```sh
python -I -B skills/grafane-radar/scripts/radar.py assess < skills/grafane-radar/examples/existing-tool.json
python -I -B skills/synapse-foundations/scripts/build.py --source skills/synapse-foundations/examples/paper-index --out ../paper-index-site
python -I -B skills/promomap/scripts/promomap.py audit skills/promomap/assets/demo/map.json skills/promomap/assets/demo/observations.json
```

The first command reports `use_existing` for the supplied `house-checker`. The second writes 24 files. The third reports two passes for fictional English and German pages. Open `../paper-index-site/index.html`. The [public catalogue](catalogue/editions.json) lists the versions, dependencies and entry points.

## Install into an agent

Use the installation procedure documented for your host. For a manual project installation in an Agent Skills-compatible project, copy only the chosen complete skill directory to that host's documented skills directory. Codex uses `.agents/skills/` at the project level and Claude Code supports `.claude/skills/`. Reopen the session or reload skills as instructed by the host. Invoke the installed skill by name and request its first-run example. A directory listing or a generated answer alone does not demonstrate local process access.

Keep the exact release and SHA-256 from the installed copy. To update, review the new release and its manifest, then replace only that skill directory in your chosen project. To remove a manually copied skill, remove only its project copy. For a host-managed installation, use the host's remove command. A moving branch may change between installations.

See [support](SUPPORT.md), [security reporting](SECURITY.md) and [the licence](LICENSE). Product names identify their respective publishers. Paid Agensi products have separate licences and purchase terms.

## TOONY PRIMITIVE

[The Primitive Web](https://toony-labs.mza91.chatgpt.site/en/knowledge/the-primitive-web/) follows one catalogue entry from drawer B to drawer C. Read it in [English](https://toony-labs.mza91.chatgpt.site/en/knowledge/the-primitive-web/), [Deutsch](https://toony-labs.mza91.chatgpt.site/de/knowledge/the-primitive-web/), [Italiano](https://toony-labs.mza91.chatgpt.site/it/knowledge/the-primitive-web/), [हिन्दी](https://toony-labs.mza91.chatgpt.site/hi/knowledge/the-primitive-web/), [简体中文](https://toony-labs.mza91.chatgpt.site/zh-hans/knowledge/the-primitive-web/) or [繁體中文](https://toony-labs.mza91.chatgpt.site/zh-hant/knowledge/the-primitive-web/).

[Download the field kit](https://toony-labs.mza91.chatgpt.site/downloads/toony-primitive-01.zip) to open the bilingual example from disk. For source only, use the [MIT release](https://github.com/mzanon0-ctrl/toony-labs-agent-tools/releases/tag/synapse-foundations-v1.0.0). The kit includes a copy of that unchanged release. [SYNAPSE records and kit checksum](https://toony-labs.mza91.chatgpt.site/discovery/primitive/v1/index.json) · [Interactive demonstration](https://toony-labs.mza91.chatgpt.site/en/synapse/in-action/).

| Product | Worked example | Agensi |
| --- | --- | --- |
| [SYNAPSE Foundations](https://toony-labs.mza91.chatgpt.site/en/products/synapse-foundations/) · SYN-S000 | [Build a bilingual site](https://toony-labs.mza91.chatgpt.site/en/knowledge/build-a-readable-website/) | [Free](https://www.agensi.io/skills/synapse-foundations) |
| [SYNAPSE Discovery Auditor](https://toony-labs.mza91.chatgpt.site/en/products/discovery-auditor/) · SYN-S001 | [Check a local HTML export](https://toony-labs.mza91.chatgpt.site/en/knowledge/audit-a-site-export/) | [US$5 once](https://www.agensi.io/skills/synapse-discovery-auditor) |
| [SYNAPSE Sitemap Engineer](https://toony-labs.mza91.chatgpt.site/en/products/sitemap-engineer/) · SYN-S002 | [Validate a public URL inventory](https://toony-labs.mza91.chatgpt.site/en/knowledge/build-a-public-sitemap/) | [US$5 once](https://www.agensi.io/skills/synapse-sitemap-engineer) |

TOONY LABS publishes these instruments and sells the two paid skills on Agensi. The paid skills are independent, optional products. Their code is absent from this repository. The MIT licence here covers the open edition of Foundations. Each Agensi distribution comes with its own terms. Prices checked 13 December 2026.
