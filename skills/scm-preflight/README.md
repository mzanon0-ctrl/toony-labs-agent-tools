# SCM Preflight

**Version 0.1.0** · [Agent instructions](SKILL.md) · Python 3.9+

A timed post can be duplicated after an interrupted request or hidden in a partial queue. Before offering another post to an editor, compare its text, identity and time against the supplied history.

## Install and reproduce

Verify the release against the publisher’s SHA-256 manifest. From the pinned repository root, install this one directory into a fresh project location. If the destination already exists, first compare versions and retain the working copy for rollback.

```sh
(
set -e
mkdir -p .agents/skills
test ! -e .agents/skills/scm-preflight
test ! -L .agents/skills/scm-preflight
cp -R skills/scm-preflight .agents/skills/
cd .agents/skills/scm-preflight
python3 -I -B scripts/preflight.py --config config.example.json --dry-run examples/input.json
python3 -I -B -m unittest discover -s tests -v
)
```

A standalone archive needs only extraction followed by the last two commands from its skill directory. For another compatible agent host, use its documented skill location. No Python package installation is required.

The sample proposes a sundial question at 10:00 UTC on 1 June 2030. The earlier post is at 09:00. A gap of exactly 60 minutes meets the example policy, so the result is `REVIEW` with `write_authorized` false. In a copy, move the earlier post to 09:00:01. The decision changes to `HOLD` with `SLOT_CONFLICT`.

## Integration contract

Invoke the CLI above as a subprocess with an argument list. Both paths must point to local UTF-8 JSON objects of at most 8 MiB each. Use the exact field sets in [configuration](config.example.json) and [input](examples/input.json). Unknown fields and duplicate JSON keys fail validation. IDs and aliases accept 1–128 ASCII letters, digits, dots, underscores or hyphens. Preserve case. Use labels for one account per file and keep the alias mapping private.

The policy binds a single target alias. The three minute limits are positive integers up to 1,440. The maximum lead is 1–365 days. Every timestamp is UTC with seconds, such as `2030-06-01T10:00:00Z`. The chosen evaluation instant is `as_of`. Both minimum and maximum lead boundaries are inclusive. Observations must be no newer than this instant and within the configured maximum age. Mark each inventory completeness flag with a JSON boolean.

Each proposed message is 1–10,000 characters with some visible text. Existing posts supply a distinct ID and message. Scheduled posts also supply `publish_at`. Ledger rows have exactly four fields as in this illustrative shape.

```json
{"release_id":"demo-3","message_digest":"5e3dd6b691bb91509b9d80bccb37218f8ffb54bf12042309d35f66261f2b5a7f","state":"RESERVED","publish_at":"2030-06-01T10:00:00Z"}
```

Add that row to the sample ledger to simulate an interruption. Only `VERIFIED` and `IMPORTED_UI` are settled states. Every ledger entry still protects its release ID, message and time. The proposal hash covers the target and complete candidate in one object. The message digest covers the stripped message as a JSON string. Both use SHA-256 over compact sorted-key UTF-8 JSON with literal Unicode. Exact caption comparison is case-sensitive. Link-like strings trigger conservative manual review. Output contains hashes, the proposed UTC time, reasons and decision, with no caption text.

Read the single JSON object from standard output. It includes `version`, `dry_run`, `config_sha256` and `input_sha256`. The two hashes cover the raw file bytes. Exit 0 reports the successful sample status. Exit 1 reports a `HOLD` with reasons. Exit 2 reports `INVALID_INPUT` on standard error for malformed or unavailable input. Invalid command arguments produce usage text and exit 2. `--version` prints the release number. The tool creates no files and uses no clock, network or credentials.

Each message needs at least one Unicode letter, number, punctuation mark or symbol. Format controls alone do not count as text.

## Capabilities and permissions

| Operation | Availability | Required access |
| --- | --- | --- |
| Local dry run | Included | Read supplied files |
| Native Page access | Separate integration | Owner-authorized project and account |
| Account mutation, scheduling or upload | Unavailable | No write scopes |
| Experimental provider adapter | None bundled | None |

Policy thresholds are local editorial choices. Completeness, rights, approval, URL safety and recovery depend on the publisher. The link heuristic can miss obfuscated links or flag dotted text. A dry run confers no posting authority.

### Optional native enrollment for a separate exporter

No OAuth enrollment is needed for this skill. For a Page queue, register your own app in [Meta for Developers](https://developers.facebook.com/apps/). Configure the supported login flow and redirect for your exporter. Have the Page administrator sign in through Meta and choose the intended Page. Consult the current [Page posts prerequisites](https://developers.facebook.com/documentation/pages-api/posts) and [Page credential flow](https://developers.facebook.com/documentation/facebook-login/guides/access-tokens). Enroll only the permissions needed for the chosen read endpoints, subject to app review. If complete scheduled inventory cannot be established, use an authorized manual export and retain any unmatched reservations.

In the separate exporter, verify the returned account, approved scopes and coverage before exporting. Store credentials in the owner's OS credential store. Test renewal after a restart and stop on withdrawal. Remove obsolete grants through the provider’s settings. Never include a credential, raw account dump or private audience data in a skill input, issue, release or chat. This independent software conveys no platform certification, endorsement or account entitlement.

## Recovery and support

On any hold, compare the account, live queue, published list and reservation history using the owning publisher. Preserve ambiguous receipts. Resolve the original attempt before considering any new action. Recheck approval after changing text, target or time. This tool cannot lock or reserve a slot.

Preserve dated originals under the owner's retention policy. Rerunning the same files has no side effects. Keep private data outside the installation. To roll back, restore the previous verified folder, then repeat its own example. For a reproducible defect, share only the version, platform, Python version, exit status and a synthetic failing case with [the maintainers](https://github.com/mzanon0-ctrl/toony-labs-agent-tools). Use private security reporting for suspected vulnerabilities.
