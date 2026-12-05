# Installing the two free skills

GRÅFANE RADAR 0.1.0 assesses whether an existing tool meets a task. SYNAPSE Foundations 1.0.0 builds a small English/German website from the supplied local content. Both editions declare Python 3.10 or later and run offline. The qualification used a local candidate checkout on Linux x86_64, Python 3.13.5 and Node.js 24.22.3. The Skills CLI requires Node.js 22.20.0 or later.

The results below cover the local installation lifecycle. Public directory visibility and external installation counts require separate provider measurements.

## Start from a verified checkout

Check out the full commit indicated by your release and compare its SHA-256 manifest. Run installation commands from an empty project directory. Substitute the absolute path of your checked-out repository for `/path/to/toony-labs-agent-tools`. Installing from a moving branch selects the files it serves at the time of installation. To move to a new release, review the new commit and repeat the pinned installation.

The pinned hosted form in Skills CLI 1.10.1 is shown below. Replace `<release-commit>` with the complete 40-character commit for the release before running it. The local-checkout commands in the next section are the path exercised by this qualification.

```sh
npx --yes skills@1.10.1 add 'mzanon0-ctrl/toony-labs-agent-tools@<release-commit>' --skill grafane-radar synapse-foundations --agent codex --copy --yes
```

### Skills CLI and Codex

```sh
npx --yes skills@1.10.1 add /path/to/toony-labs-agent-tools --list
npx --yes skills@1.10.1 add /path/to/toony-labs-agent-tools --skill grafane-radar synapse-foundations --agent codex --copy --yes
npx --yes skills@1.10.1 list --agent codex --json
```

The first command lists the source. The second copies both tools into `.agents/skills/` in your project. Run one of the worked examples from the project directory.

```sh
(cd .agents/skills/grafane-radar && python3 -I -B scripts/radar.py assess < examples/existing-tool.json)
(cd .agents/skills/synapse-foundations && python3 -I -B scripts/build.py --source examples/paper-index --out ../../../paper-index-example)
```

RADAR selects `house-checker` with `classification` set to `sufficient` and `action` set to `use_existing`. Foundations creates `paper-index-example` in the project with 24 files and the tree SHA-256 `c89b6b55fd315625eea39f3e45f8c97ab04d676a037cbd87955784c7620e00a3`. Choose a fresh output directory for each changed source. Linux Codex 0.172.0-alpha.2 independently discovered both installed skills and executed their commands through the local app-server.

```sh
npx --yes skills@1.10.1 remove grafane-radar synapse-foundations --agent codex --yes
```

### Claude Code

In Claude Code 2.1.337 the following commands validate the local marketplace, register it in the current user's configuration and install the two plugins individually.

```sh
claude plugin validate /path/to/toony-labs-agent-tools
claude plugin marketplace add /path/to/toony-labs-agent-tools
claude plugin install grafane-radar@toony-labs-agent-tools
claude plugin install synapse-foundations@toony-labs-agent-tools
claude plugin list --json
claude plugin details grafane-radar@toony-labs-agent-tools
claude plugin details synapse-foundations@toony-labs-agent-tools
```

The host listed one skill per plugin. Its installed files matched the distributed originals and both examples ran from that cache with Python. In a signed-in Claude session, the namespaced commands are `/grafane-radar:grafane-radar` and `/synapse-foundations:synapse-foundations`. Both dispatches reached the sign-in prompt in the offline test. Authenticated model execution and native Windows or macOS execution await separate qualification.

```sh
claude plugin uninstall grafane-radar@toony-labs-agent-tools
claude plugin uninstall synapse-foundations@toony-labs-agent-tools
claude plugin marketplace remove toony-labs-agent-tools
```

See the [Skills CLI reference](https://www.skills.sh/docs/cli), the [Claude Code marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace) and the [support instructions](../SUPPORT.md).
