# Channel Clock

**Version 0.1.0** · [Agent instructions](SKILL.md) · Python 3.9+ with system IANA time zone data

Two apparently separate slots can collide across a clock change. This tool projects local slots to UTC, preserves the local daily cap and catches repeated media on each destination.

## Install and reproduce

Verify the release against the publisher’s SHA-256 manifest. From the pinned repository root, install this one directory into a fresh project location. If the destination already exists, first compare versions and retain the working copy for rollback.

```sh
(
set -e
mkdir -p .agents/skills
test ! -e .agents/skills/channel-clock
test ! -L .agents/skills/channel-clock
cp -R skills/channel-clock .agents/skills/
cd .agents/skills/channel-clock
python3 -I -B scripts/clock.py --config config.example.json --dry-run examples/input.json
python3 -I -B -m unittest discover -s tests -v
)
```

A standalone archive needs only extraction followed by the last two commands from its skill directory. For another compatible agent host, use its documented skill location. No Python package installation is required. Verify that your OS supplies the requested zone, including Europe/Berlin for the example. Minimal Linux images may require the distribution’s tzdata package. Record the OS timezone data version alongside the result for replay.

In Berlin on 30 March 2025, the clock jumps forward. The sample's 01:30 and 03:30 become 00:30 and 01:30 UTC. Expect `CLEAR` for two slots with a minimum gap of 60 minutes. In a copy, change the later slot to 02:30. That local minute never occurs. Expect `HOLD` and `UNRESOLVED_LOCAL_TIME`.

## Integration contract

Invoke the CLI above as a subprocess with an argument list. Both paths must point to local UTF-8 JSON objects of at most 8 MiB each. Use the exact field sets in [configuration](config.example.json) and [input](examples/input.json). Unknown fields and duplicate JSON keys fail validation. IDs and aliases accept 1–128 ASCII letters, digits, dots, underscores or hyphens. Preserve case. Use labels for one account per file and keep the alias mapping private.

The policy names an IANA zone, a daily slot limit and a minimum interval in elapsed minutes. Both integers must lie between 1 and 1,440 inclusive. Supply a nonempty `slots` list of complete records. Use a distinct channel alias for each destination. Give each release, slot, caption and asset a stable identifier. Reuse an existing caption or asset ID for identical content. Only `asset_id` may be null. Local timestamps use minute precision without an offset, such as `2025-03-30T01:30`.

Within each channel, a repeated slot, release, copy or media ID produces a hold. Gaps are measured even across midnight. A gap exactly on the configured limit passes. The daily counter restarts on the local calendar date. Separate channels can share a slot. The result includes the original slot count, sorted resolvable timeline, zone, issues identified by channel and slot and the smallest same-channel interval in minutes. This minimum is null when no two resolved slots share a channel. Unresolved slots appear in issues only. `RESERVED_HOUR` means the configured interval was breached, including when it differs from an hour.

Read the single JSON object from standard output. It includes `version`, `dry_run`, `config_sha256` and `input_sha256`. The two hashes cover the raw file bytes. Exit 0 reports the successful sample status. Exit 1 reports a `HOLD` with reasons. Exit 2 reports `INVALID_INPUT` on standard error for malformed or unavailable input or an unknown timezone. Invalid command arguments produce usage text and exit 2. `--version` prints the release number. The tool creates no files and uses no clock, network or credentials.

## Capabilities and permissions

| Operation | Availability | Required access |
| --- | --- | --- |
| Local dry run | Included | Read supplied files and local zone database |
| Native calendar or Page access | Separate integration | Owner-authorized project and account |
| Account mutation, scheduling or upload | Unavailable | No write scopes |
| Experimental provider adapter | None bundled | None |

The clock checks supplied slots only. External timers must be expanded to concrete dates by their owner before checking. Feed capacity does not imply publication rights. Rule expansion, credential access, scheduling and retries are outside this module.

### Optional native enrollment for a separate exporter

No OAuth enrollment is needed for this skill. For a Page queue, register your own app in [Meta for Developers](https://developers.facebook.com/apps/). Configure the supported login flow and redirect for your exporter. Have the Page administrator sign in through Meta and choose the intended Page. Consult the current [Page posts prerequisites](https://developers.facebook.com/documentation/pages-api/posts) and [Page credential flow](https://developers.facebook.com/documentation/facebook-login/guides/access-tokens). Enroll only the permissions needed for the chosen read endpoints, subject to app review. If complete scheduled inventory cannot be established, use an authorized manual export and retain any unmatched reservations.

In the separate exporter, verify the returned account, approved scopes and coverage before exporting. Store credentials in the owner's OS credential store. Test renewal after a restart and stop on withdrawal. Remove obsolete grants through the provider’s settings. Never include a credential, raw account dump or private audience data in a skill input, issue, release or chat. This independent software conveys no platform certification, endorsement or account entitlement.

## Recovery and support

Keep existing reservations intact. When a minute occurs twice or never occurs, request a unique local minute from the owner. Change only a reviewed candidate in a fresh copy. Recheck all channels together and confirm the future UTC times in the native scheduler before any separate release.

Preserve dated originals under the owner's retention policy. Rerunning the same files has no side effects. Keep private data outside the installation. To roll back, restore the previous verified folder, then repeat its own example. For a reproducible defect, share only the version, platform, Python version, exit status and a synthetic failing case with [the maintainers](https://github.com/mzanon0-ctrl/toony-labs-agent-tools). Use private security reporting for suspected vulnerabilities.
