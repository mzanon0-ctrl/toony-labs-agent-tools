# TOONY LABS agent tools

Two offline tools for choosing an existing capability and building an agent-readable website. Each directory is a portable Agent Skill. Bring a local Python interpreter and a host that can run a process when you want to execute the examples.

| Skill | First result | Version |
| --- | --- | --- |
| [GRÅFANE RADAR](skills/grafane-radar/SKILL.md) | Check whether a local EPUB inspector already satisfies an editor's acceptance criteria | 0.1.0 |
| [SYNAPSE Foundations](skills/synapse-foundations/SKILL.md) | Generate and open a bilingual website with eight edition manifests | 1.0.0 |

## Try a pinned checkout

Use the Git commit identified by the release you intend to run. From the repository root, run the commands below. Select a fresh destination outside the checkout for the generated site.

```sh
python -I -B skills/grafane-radar/scripts/radar.py assess < skills/grafane-radar/examples/existing-tool.json
python -I -B skills/synapse-foundations/scripts/build.py --source skills/synapse-foundations/examples/paper-index --out ../paper-index-site
```

The first command reports `use_existing` for the supplied `house-checker`. The second writes 24 files. Open `../paper-index-site/index.html`. The [public catalogue](catalogue/editions.json) lists the versions, dependencies and entry points.

## Install into an agent

Use the installation procedure documented for your host. For a manual project installation in an Agent Skills-compatible project, copy only the chosen complete skill directory to that host's documented skills directory. Codex uses `.agents/skills/` at the project level and Claude Code supports `.claude/skills/`. Reopen the session or reload skills as instructed by the host. Invoke the installed skill by name and request its first-run example. A directory listing or a generated answer alone does not demonstrate local process access.

Keep the exact release and SHA-256 from the installed copy. To update, review the new release and its manifest, then replace only that skill directory in your chosen project. To remove a manually copied skill, remove only its project copy. For a host-managed installation, use the host's remove command. A moving branch may change between installations.

See [support](SUPPORT.md), [security reporting](SECURITY.md) and [the licence](LICENSE). Product names identify their respective publishers. Paid Agensi products have separate licences and purchase terms.
