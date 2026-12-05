---
name: synapse-foundations
description: Compile a small local collection of Markdown and JSON into an English and German starter website with HTML, edition manifests, a relationship graph and a disclosed internal recommendation. Use for a worked example of an agent-readable site or to build an explicitly chosen local source.
license: MIT
compatibility: Python 3.10+ with local file and process access. The builder uses the standard library and runs offline. English and German website templates are included.
metadata:
  author: TOONY LABS
  version: "1.0.0"
---

# SYNAPSE Foundations

Build the Paper Index example from this skill directory. Choose an output path whose parent exists, outside the installed skill. The example below places the generated site in a new directory beside this skill.

```sh
python -I -B scripts/build.py --source examples/paper-index --out ../paper-index-site
```

Open `../paper-index-site/index.html`. Follow the English tutorial or its German edition to the printable drawer card. The eight edition manifests under `manifests/v1/` describe four public entries and their relationships. Inspect `registry/v1/index.json` for the public graph. The original fixture produces 24 files and the tree digest in [the expected build report](references/expected-build.json).

For a user's own site, copy `examples/paper-index/` to their chosen working directory. Edit the source and build to a separate destination. Preserve the logical IDs when correcting a translation. Use a fresh output directory for changed content. Ask before deploying generated files to a public host. An unchanged build can be run into the same output again.

Report the actual command, number of public files, tree digest and any input errors. A host without a local runner can explain the source contracts and expected result. The sample data are fictional. Read [the authoring guide](references/authoring.md) and [the licence](LICENSE).
