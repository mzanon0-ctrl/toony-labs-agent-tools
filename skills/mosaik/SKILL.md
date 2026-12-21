---
name: mosaik
description: Preflight a complete nine-tile editorial grid from local assets, captions and queue slots. Use for MOSAIK row-major and reverse-order checks, duplicate detection, spacing or the complete-master fallback.
license: MIT
metadata:
  author: TOONY LABS
  version: "0.1.0"
---

# MOSAIK

1. Work with one composition, one channel and a frozen queue snapshot. Preserve the original master. Use the [grid contract](README.md#input-contract) for the master, nine files and ordered slots. No credentials or live access are required.
2. Check that the owner can substantiate newest-first, three-column visual order and that each tile can stand alone. Leave unconfirmed flags false. The example uses simulated evidence.
3. In this directory run the local example, then substitute the owner's local copy.

```sh
python3 -I -B scripts/mosaik.py plan examples/grid.json --dry-run
```

4. Report the full visual and transmission order, UTC counts and any hold. An incomplete result keeps the complete master private. Never dispatch a partial group or infer provider delivery from timestamps.
5. A passing result is a private plan. The owner must independently reconcile native records and handle a complete group reservation. Stop on ambiguous delivery. Do not retry a post.
