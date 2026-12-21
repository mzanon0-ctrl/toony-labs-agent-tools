# Install one editorial tool

Use a fresh project. Choose a versioned archive and its SHA-256 from the same verified release. Verify the digest from an independent trusted copy when possible. For Channel Clock, use a system with IANA timezone data.

```
(
set -e
# Example from the directory containing the archive and checksum
shasum -a 256 -c channel-clock-v0.1.0.zip.sha256
mkdir -p .agents/skills
test ! -e .agents/skills/channel-clock
test ! -L .agents/skills/channel-clock
python3 -I -B -m zipfile -e channel-clock-v0.1.0.zip .agents/skills/
cd .agents/skills/channel-clock
shasum -a 256 -c SHA256SUMS
python3 -I -B scripts/clock.py --config config.example.json --dry-run examples/input.json
python3 -I -B -m unittest discover -s tests -v
)
```

On Linux use `sha256sum` in place of `shasum -a 256`. Expect two slots separated by 60 minutes. Reload the selected host and invoke the installed skill by name. A process-capable host is necessary for execution. The catalogue contains the first-run command for every other skill. For a source checkout, use the full commit indicated by its release and follow the README in the selected directory.

| Capability | All five editions | Required access |
|---|---|---|
| Offline analysis | Local dry run and JSON result | Read access to the selected inputs |
| Native account read | Separate exporter only | No scopes used by these tools |
| Native write | Unavailable | None |
| Experimental integrations | Excluded | None |

Each adopter controls their own account and credentials. Use the provider enrollment notes in the selected README only if a separate authorized exporter is needed. Provider-specific availability, review and consent apply. No endorsement is implied. Preserve the original bundle and input hashes. To recover, restore the previous complete directory and verify its own manifest. Never use an offline plan as evidence of delivery.
