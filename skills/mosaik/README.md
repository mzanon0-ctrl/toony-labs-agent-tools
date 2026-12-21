# MOSAIK · 0.1.0

A nine-panel picture can break when a feed puts the newest tile first, a draft repeats an asset or an unrelated reservation lands in the middle. Rehearse the full group against a local snapshot and preserve the original master.

## Install and reproduce

Use Python 3.9 or later with the standard library and local file access. Verify the pinned checkout or archive against the distributor's SHA-256 manifest. From the repository root, copy the complete directory into a fresh project. Keep the previous version intact.

```sh
(
set -e
mkdir -p ../grid-demo/.agents/skills
test ! -e ../grid-demo/.agents/skills/mosaik
test ! -L ../grid-demo/.agents/skills/mosaik
cp -R skills/mosaik ../grid-demo/.agents/skills/
cd ../grid-demo/.agents/skills/mosaik
python3 -I -B -m unittest discover -s tests -v
python3 -I -B scripts/mosaik.py plan examples/grid.json --dry-run
)
```

For an extracted standalone copy run the last two commands inside the skill directory. Reload the host for [SKILL.md](SKILL.md) discovery. The command also runs without an agent. The tests use a temporary directory.

## First result

Inspect the synthetic [palette master](examples/palette.svg). Tile 1 is flax at top left. Tile 9 is deep teal at bottom right. The example simulates verified newest-first display and uses one empty queue. Each group of three is timed at 10:00, 14:00 and 18:00 UTC.

| UTC date | First | Second | Third |
| --- | --- | --- | --- |
| 2030-05-01 | 9 | 8 | 7 |
| 2030-05-02 | 6 | 5 | 4 |
| 2030-05-03 | 3 | 2 | 1 |

Expect exit 0, `PRIVATE_GROUP_PLAN_ONLY`, `transmission_order` from 9 to 1, three daily counts of 3, `submitted=false` and no native IDs. Copy the full example directory elsewhere and set `visual_verified` to false. The planner now exits 2 with `KEEP_COMPLETE_MASTER`. Even a passing rehearsal leaves the full-group reservation on hold.

## Input contract

Use [grid.json](examples/grid.json) as the exact schema. Include only listed fields. Files are UTF-8 JSON, at most 1 MiB each, with unique keys. Store the local media next to the grid. The planner checks raw bytes without launching a media viewer.

- Provide a stable `composition_id`, `execution_enabled=false` and a pinned master. Set `visual_verified` to true only with independent evidence for the intended display. The tool cannot verify that assertion or later platform changes.
- Use nine row-major visual positions. Row and column count from 1. Transmission index equals 10 minus visual index. Include a distinct slot ID, release ID and a whole-second UTC timestamp ending in Z. Supply a nonempty caption and its exact UTF-8 SHA-256, alternative text, a pinned asset, a standalone review flag and a null native ID.
- Media references contain a filename and lowercase SHA-256. Use single, regular files from 1 byte to 64 MiB with no symlinks. IDs and filenames start with a lowercase ASCII letter or digit and use at most 96 lowercase letters, digits, dots, underscores or hyphens. Keep private provider IDs elsewhere.
- Include all relevant existing slots for the same channel, including adjacent guard periods and all affected UTC days. Each entry uses `slot_id`, `release_id`, `utc`, `asset_id` (media SHA-256) and `caption_digest` (caption SHA-256). Intervening entries break the group. Use an empty array only for a verified clear window or a simulation.
- Copy [config.example.json](config.example.json) to adjust the minimum gap from 3,600 through 86,400 seconds and the UTC daily limit from 1 through 3. These are local planning limits. Independently enforce the owner's local-day rules and provider requirements.

## CLI and integration

```text
python3 -I -B scripts/mosaik.py plan GRID.json [--config CONFIG.json] [--dry-run]
python3 -I -B scripts/mosaik.py --version
```

The packaged config is the default. Dry run is always active. A valid invocation returns one JSON object on stdout. Require exit 0, a complete ordered list of nine slot IDs, matching file fingerprints and the private-plan status. Counts include supplied existing entries. Exit 2 means hold. A fallback indicates which check failed. It cannot certify a damaged master. Invalid command syntax writes usage to stderr. Treat all other errors or incomplete output as a hold.

| Capability | Permission and status |
| --- | --- |
| File hashes, geometry, order, duplication, timing | Offline, local read only |
| Image decoding, crop comparison or accessibility quality | Independent review required |
| Provider access or OAuth | Absent, no scopes requested |
| Reserve, upload, publish or retry | Absent, zero writes |
| Live adjacency | Unverified hypothesis requiring separate observation |

## Accounts, recovery and support

No OAuth enrollment is needed. If an external queue reader is required, use your own approved developer project and account. Choose the supported login flow for the target provider and account type, such as the [Instagram Platform](https://developers.facebook.com/docs/instagram-platform/). Configure that separate application's callback, request only the necessary approved read access and authorize in the provider's interface. Check account identity and revocation in that reader. Keep grants in the OS credential manager. If read access cannot establish a clear queue, hold the plan. No provider affiliation or certification is implied.

Duplicate slot IDs, releases, exact captions or media bytes block the whole group. Repeated dry runs create no bookings. After a collision, preserve the prior plan, reconcile the entire queue and rerun a new snapshot. On ambiguous native outcomes stop and inspect the owner system before considering any further action. Restore the prior verified directory to roll back the tool. Uninstall by removing only your installed copy.

Use trusted, stable local directories and approved assets. Supply no personal records or credentials. Keep outputs private. For support use the distributing repository with version, OS, Python version, exit code and a synthetic reproducer. Report security issues privately through the repository's vulnerability reporting channel or request a confidential contact from its maintainer. See [component notices](NOTICE.md).
