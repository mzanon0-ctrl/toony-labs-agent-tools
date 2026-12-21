# Channel Catalogue

**Version 0.1.0** · [Agent instructions](SKILL.md) · Python 3.9+

Three feed entries may hide one missing video. Compare direct IDs with the original page sequence, then inspect language coverage without treating repeated entries as new releases.

## Install and reproduce

Verify the release against the publisher’s SHA-256 manifest. From the pinned repository root, install this one directory into a fresh project location. If the destination already exists, first compare versions and retain the working copy for rollback.

```sh
(
set -e
mkdir -p .agents/skills
test ! -e .agents/skills/channel-catalogue
test ! -L .agents/skills/channel-catalogue
cp -R skills/channel-catalogue .agents/skills/
cd .agents/skills/channel-catalogue
python3 -I -B scripts/catalogue.py --config config.example.json --dry-run examples/input.json
python3 -I -B -m unittest discover -s tests -v
)
```

A standalone archive needs only extraction followed by the last two commands from its skill directory. For another compatible agent host, use its documented skill location. No Python package installation is required.

The sample has three videos and three feed rows. Page two repeats demo-a, leaving demo-c unobserved in the feed. Expect `RECONCILE`, one repeated row, two distinct feed videos and four complete language pairs out of six. In a copy, use item c1 for demo-c in the second page. The status becomes `MATCH`. The two text gaps remain.

## Integration contract

Invoke the CLI above as a subprocess with an argument list. Both paths must point to local UTF-8 JSON objects of at most 8 MiB each. Use the exact field sets in [configuration](config.example.json) and [input](examples/input.json). Unknown fields and duplicate JSON keys fail validation. IDs and aliases accept 1–128 ASCII letters, digits, dots, underscores or hyphens. Preserve case. Use labels for one account per file and keep the alias mapping private.

Configure one owner alias and 1–64 unique target languages. Use two- or three-letter base codes, optionally followed by hyphenated ASCII subtags of 2–8 letters or digits. Use the same owner alias at every level. The direct video array must be nonempty. Every direct ID is unique. Supply string title and description fields, the default language (null if unknown) and a localization object keyed by language. Each edition contains a title and description. Keep `pages` as arrays of rows, including repeated occurrences. One upload item cannot point to two videos.

The JSON result counts rows, distinct feed videos, repeated occurrences and complete cells. Occurrence locations start at one for page and row. Case matters for IDs. A repeated video may have a different item ID. Missing and extra IDs are reported separately. `RECONCILE` flags feed differences, repetition or an inconsistent default. `MATCH` indicates that these checks found no differences.

The coverage matrix uses lowercase language keys. Base-language targets accept regional variants. Use explicit script codes to keep Simplified and Traditional Chinese distinct. A full pair must come from the same edition. Blank fields yield `incomplete` and missing observations yield `unknown`. Where the default localization differs from the original base text, the base wins for counting and `default_conflicts` calls for manual inspection.

Read the single JSON object from standard output. It includes `version`, `dry_run`, `config_sha256` and `input_sha256`. The two hashes cover the raw file bytes. Exit 0 means the comparison ran, including cases with differences. Branch on the JSON status. Exit 2 reports `INVALID_INPUT` on standard error for malformed or unavailable input. Invalid command arguments produce usage text and exit 2. `--version` prints the release number. The tool creates no files and uses no clock, network or credentials.

## Capabilities and permissions

| Operation | Availability | Required access |
| --- | --- | --- |
| Local dry run | Included | Read supplied files |
| Native YouTube access | Separate integration | Owner-authorized project and account |
| Account mutation, scheduling or upload | Unavailable | No write scopes |
| Experimental provider adapter | None bundled | None |

Coverage counts observations, independent of visibility or editorial quality. This comparison cannot prove feed completeness, infer missing metadata from audio or subtitles, explain the provider’s behavior or identify a preferred language for a video.

### Optional native enrollment for a separate exporter

No OAuth enrollment is needed for this skill. For YouTube, use your own [Google Cloud project](https://console.cloud.google.com/) and enable the YouTube Data API. Configure the app audience, eligible test accounts and a Desktop OAuth client. Follow [Google’s desktop authorization flow](https://developers.google.com/identity/protocols/oauth2/native-app) with a system browser, PKCE and a loopback callback. Request only [youtube.readonly](https://developers.google.com/youtube/data/reference/rest/v3/playlistItems/list). Select the intended channel. Preserve the direct inventory independently of the uploads playlist. Keep page tokens confined to the exporter and map only the fields in the synthetic example.

In the separate exporter, verify the returned account, approved scopes and coverage before exporting. Store credentials in the owner's OS credential store. Test renewal after a restart and stop on withdrawal. Remove obsolete grants through the provider’s settings. Never include a credential, raw account dump or private audience data in a skill input, issue, release or chat. This independent software conveys no platform certification, endorsement or account entitlement.

## Recovery and support

Keep the original page boundaries and both source snapshots. Recheck disputed IDs individually in the owner’s inventory, then compare a fresh complete pagination run. Never infer that a replacement upload, metadata write or subtitle change is required from this comparison.

Preserve dated originals under the owner's retention policy. Rerunning the same files has no side effects. Keep private data outside the installation. To roll back, restore the previous verified folder, then repeat its own example. For a reproducible defect, share only the version, platform, Python version, exit status and a synthetic failing case with [the maintainers](https://github.com/mzanon0-ctrl/toony-labs-agent-tools). Use private security reporting for suspected vulnerabilities.
