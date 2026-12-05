---
name: grafane-radar
description: Assess one agent capability against a declared task, available input, runtime, permissions and local tool evidence. Use before buying or installing another tool, when checking whether an existing checker is sufficient, or to distinguish an actual capability gap from a missing file or permission.
license: MIT
compatibility: Python 3.10+ and a local process runner. The included command reads a JSON packet on standard input and writes a report on standard output. Offline.
metadata:
  author: TOONY LABS
  version: "0.1.0"
---

# GRÅFANE RADAR

First ask what result the caller expects, which input is available and what counts as success. For a known simple task, the caller can use their existing tools directly. Use RADAR when comparing declared capabilities would resolve a real question.

Run from this skill directory. The supplied synthetic example describes an editor with an EPUB file, a local checker and a declared earlier run covering the required chapter-link check.

```sh
python -I -B scripts/radar.py assess < examples/existing-tool.json
```

Look for `classification: sufficient`, `action: use_existing` and `selected: ["house-checker"]` in the resulting JSON. The caller can proceed with the existing checker at zero acquisition cost. This example evaluates the declared run evidence. Actual EPUB inspection takes a separate tool and file.

To see how a missing input changes the answer, run the command with `examples/editorial-intake.json`. To test a different task, copy the example and edit the requirement, inventory and accepted evidence from the user's own facts. Write the packet locally and pass it through standard input. A complete inventory requires an explicit declaration. Review uncertain capabilities or permissions with the caller.

Read the primary action before listing alternatives. Present any catalogue price with its observation date and supplier. TOONY LABS sells eleven of the thirteen catalogue entries. A catalogue suggestion grants no authorization to install, buy or execute software. Keep input packets and locally produced reports within the user's chosen destination.

This public edition assesses one independent requirement and its bundled catalogue. The full RADAR product handles multi-requirement dependency graphs, reassessment and redacted demand export. See [the input guide](references/input.md) and [the licence](LICENSE).
