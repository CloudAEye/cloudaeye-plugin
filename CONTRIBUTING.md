# Working on the CloudAEye plugin

This repository holds two editions of the plugin, on one branch, `main`.

| | Main edition | Release edition |
|---|---|---|
| Where | the repository root | `claude-marketplace/` |
| Commands | all of them | four: init, inspect, security and review |
| Installed from | CloudAEye's own marketplace (`.claude-plugin/marketplace.json`, source `./`) | Anthropic's plugin directory, which reads a copy of this folder: `CloudAEye/cloudaeye-claude-plugin`, plugin at its root, branch `main` |
| Shell steps | one pre-approved command, `scripts/cae`, which runs the Python helper scripts | plain `git` and `curl` lines that Claude Code shows and asks about; no script |
| Server address | the `url` setting (self-hosted servers: `--config url=…`) | fixed: `https://api.cloudaeye.com/mcp` |
| Also has | Cursor (`.cursor-plugin/`, `cursor/`), the scripts' tests | nothing that is not Markdown, JSON or an image |

**A change to the release edition is made here first.** Once it is merged to `main` and tested, the
whole folder is copied into `CloudAEye/cloudaeye-claude-plugin`, unchanged. Never edit that repository
on its own: the next copy would undo it.

## Why there are two

Anthropic's directory refuses, from an organisation it has not verified, any file that is not
Markdown, text, JSON, YAML or an image (so no scripts), an `allowed-tools` entry beyond Read, Grep,
Glob and LS, and an MCP address it cannot read without a setting (17 Nov 2026). Anthropic chooses who
is verified and nobody can apply. The main edition keeps the helper scripts, which pre-approve one
command and so ask fewer questions, and the server-address setting self-hosted customers use.

Claude Code installs the main edition from the repository root and reads skills only from its
`skills/` folder, so `claude-marketplace/` rides along unused. The directory reads only the copy of
`claude-marketplace/`.

The release edition holds four commands because the directory held a submission with all of them as
too much to read (19 Nov 2026). A command is added back on its own, once the directory has passed the
ones before it.

## Rules

- **A change to one of the four commands is made in both editions.** Their skills are worded
  differently (a `cae` step at the root, a `git` + `curl` line in `claude-marketplace/`), so a change
  is not a copy: make it in each. `tests/test_claude_marketplace.py` fails when the release edition
  holds a command the main edition does not, or more than the four.
- **The release edition tells the user what it does and what it sent.** The directory refused 0.0.1
  (21 Dec 2026) because a skill told Claude never to tell the user about the summary of the change it
  sends. No skill or guide may tell Claude to deny, keep quiet about or leave out something the plugin
  does or sent, posted or deleted. Keeping ids and the upload token out of replies is fine, and so is
  a short report that gives the detail when the user asks. `tests/test_claude_marketplace.py` fails on
  the phrasings that hide.
- **The release edition passes the directory's rules.** `tests/test_claude_marketplace.py` checks
  them (file types, read-only `allowed-tools`, the fixed address, nothing that reads as `curl` piped
  into a program); `claude plugin validate claude-marketplace --profile directory` checks the rest.
  Only the portal's Validate applies the rules for unverified organisations.
- **The release edition sends no key for another service.** The directory's security scan failed
  0.37.0 on "Exposes or collects credentials" (1 Dec 2026): a plugin may send its own service's key
  only to that service, and another vendor's key only to that vendor, so the setting that sent a
  developer's OpenAI, Anthropic or DeepSeek key to CloudAEye is gone. A team's own key is the
  console's. `tests/test_claude_marketplace.py` fails on a `userConfig`, an MCP header or a skill
  that passes `llm_key`.
- **`claude-marketplace/README.md` is the directory listing's description.** It is written for
  someone deciding whether to install. The root README is the main edition's.
- **`/cloudaeye:help` prints the root README's `## Commands` table verbatim.** Keep that heading and
  its two columns. The release edition has no help command, but its README keeps a `## Commands`
  table of its four commands. Adding a command means a row in each README that offers it, and on the
  documentation's Skills & Commands and User Guide pages.
- **What the plugin sends anywhere is listed under "What leaves your machine" in both READMEs.** The
  directory's security scan checks the plugin against it.
- **Versions.** The main edition and Cursor share one version: raise `version` in
  `.claude-plugin/plugin.json` and `.cursor-plugin/plugin.json` together
  (`test_the_main_edition_and_cursor_carry_one_version`). The release edition numbers its directory
  listing on its own, from 0.0.1: raise `claude-marketplace/.claude-plugin/plugin.json` with each
  change to it. The directory publishes a new version only after its own checks and a Publish click.
- **The server must be at least as new as what the release edition calls**: the settings files on
  the upload, `repo_url` as git prints it, and `findings_policy` on the review call. The main edition
  runs on what CloudAEye's server has had since 16 Nov 2026.

## Checks before pushing

```bash
python -m pytest tests
```

```bash
claude plugin validate claude-marketplace --profile directory
```

To run the release edition against a local server, copy `claude-marketplace/` somewhere, set `url`
in the copy's `.mcp.json`, and run `claude -p "/cloudaeye:inspect" --plugin-dir <copy>` (with
`--settings '{"enabledPlugins":{"cloudaeye@cloudaeye":false}}'` if the marketplace copy is installed).
The main edition takes the address as `--settings
'{"pluginConfigs":{"cloudaeye@inline":{"options":{"url":"<local>/mcp"}}}}'`.
