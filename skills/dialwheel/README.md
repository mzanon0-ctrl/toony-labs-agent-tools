# DIALwheel · 0.1.0

A translated article can point to the right topic but carry the wrong local hashtag. Audit the approved four-role assignment against a separate export of local routes, then compare the resolved tags with a short list of observed spellings.

## Install and reproduce

Use Python 3.9 or later with its standard library and local file access. No package installation is required. Verify the pinned checkout or archive against the distributor's SHA-256 manifest. From the repository root, copy the complete skill to a new project directory. Keep an existing installation intact until the new copy passes.

```sh
(
set -e
mkdir -p ../print-demo/.agents/skills
test ! -e ../print-demo/.agents/skills/dialwheel
test ! -L ../print-demo/.agents/skills/dialwheel
cp -R skills/dialwheel ../print-demo/.agents/skills/
cd ../print-demo/.agents/skills/dialwheel
python3 -I -B -m unittest discover -s tests -v
python3 -I -B scripts/dialwheel.py audit examples/edition.json --dry-run
)
```

For a standalone archive start in the extracted skill directory and run the last two commands. Reload the host's skills to use [SKILL.md](SKILL.md). The CLI works independently. Use a disposable project for testing.

## First result

The fictional article *First print* is in German. Its revision 2 assignment links the workshop, technique, paper and studio in that order. Expect exit 0, `status=VERIFIED`, `matched_terms=1` and these ordered tags.

| Role | Path | Tag | Observation |
| --- | --- | --- | --- |
| series | /de/druckwerkstatt/ | #Druckwerkstatt | UNKNOWN |
| subject | /de/linolschnitt/ | #Linolschnitt | SEEN |
| context | /de/papier/ | #Papier | UNKNOWN |
| entity | /de/nord/ | #AtelierNord | UNKNOWN |

The input spelling `linolschnitt` matches after Unicode NFC normalization, case folding and removal of one leading hash. A match gives no evidence that the article generated a visit. Try changing the candidate revision to 1 in a copy. Expect exit 2 and `registry revision changed`.

## Input contract

Use [edition.json](examples/edition.json) as the exact schema and copy [config.example.json](config.example.json) outside the installation. Input and config each accept at most 1 MiB of UTF-8 JSON. Use regular files, unique keys and the listed fields only.

- `registry` holds one article slice from a reviewed `toony.dialwheel/1` registry, its positive integer revision, exactly four topic entries and one four-role assignment. Keep the full source separately. Every topic needs labels and hashtags in all configured locales. English supplies the default hashtag. Use 2–50 characters including #, starting with a letter after # and continuing with Unicode letters, marks or numbers.
- `candidate` records article ID, locale and a proof from the approved assignment. Its revision and ordered topic IDs must match. These checks detect drift between supplied records. Authenticate their origin separately.
- `routes` records the four distinct local paths and exact edition labels keyed by topic ID. Use root-relative directory paths starting with the lowercase locale and ending in a slash. Path segments allow ASCII letters, digits, underscore, hyphen and tilde. No pages are fetched.
- `observed_terms` holds zero to 25 unique aggregate hashtag spellings. Keep personally identifying details out. Empty input yields four unknowns.
- `locales` is the configuration list. Include en. For example, a six-language registry could use en, de, it, hi, zh-Hans and zh-Hant. All configured spellings are checked. Routes apply to the selected edition only.

## CLI and integration

```text
python3 -I -B scripts/dialwheel.py audit EDITION.json [--config CONFIG.json] [--dry-run]
python3 -I -B scripts/dialwheel.py --version
```

The packaged config is the default. Dry run is always active. Read one JSON object from standard output after a valid invocation. A successful result includes version, both file hashes, article, locale, registry revision, ordered tags, resolved topics, spellings seen and match count. Exit 2 with HOLD means **stop**. Invalid command syntax writes usage to stderr and exits 2. Treat other errors or incomplete output as a failed check. Output labels and routes remain untrusted. Escape them in downstream views.

| Capability | Permission and status |
| --- | --- |
| Resolve supplied roles and compare terms | Offline, read two local files |
| Native API or OAuth | Absent, no scopes requested |
| Register topics, alter metadata or publish | Absent, zero writes |
| Traffic attribution or ranking prediction | Unsupported |

## Accounts, recovery and support

No OAuth enrollment is needed. To obtain optional source data separately, use your own authorized account and project. For a YouTube reader, enable the required Data and Analytics APIs and configure a Desktop client following [Google's native OAuth flow](https://developers.google.com/identity/protocols/oauth2/native-app). Use the system browser and PKCE. Check the [report scope requirements](https://developers.google.com/youtube/analytics/reference/reports/query) for read-only channel and non-monetary Analytics access. Verify account and channel, store grants only in your OS credential manager and test renewal and revocation in that separate reader. Share only permitted aggregate spellings with the skill. No provider affiliation or certification is implied.

Repeated runs read the same files without changing them. Duplicate topic IDs, paths, normalized tags, terms or JSON keys stop the check. Preserve the approved inputs, compare any mismatch with the owner and rerun a fresh copy. Use the two fingerprints to deduplicate results in your own system. For rollback restore the prior verified directory. Uninstall by removing only the installed copy.

Keep reports private. Never pass account secrets as arguments or data. For support use the distributing repository's issue tracker with this version, OS, Python version, exit code and a synthetic reproducer. Send security concerns via private vulnerability reporting or request a confidential channel from the maintainer. See [component notices](NOTICE.md).
