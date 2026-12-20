# CloudAEye Plugin

**Govern code at AI speed.**

Coding agents are flooding engineering pipelines with massive PRs faster than teams can validate, prioritize, understand, and secure them. CloudAEye **Review Intelligence** brings intelligent code review and governance directly into your coding agent workflow, helping you ship code with confidence. In an independent open-source benchmark of AI code review tools, CloudAEye ranked #1 with a 66.7% F1 score, outperforming 20 other tools evaluated ([see the results](https://www.cloudaeye.com/products/code-review/benchmark-2026/)). And it’s free for developers.

With the CloudAEye plugin, you can automate code reviews and streamline your entire software development workflow.

Use `cloudaeye:ultrareview` to tell a low-risk PR that is approved for merge from one that needs a human review, `cloudaeye:review` to identify bugs and correctness issues, `cloudaeye:slop-score` to detect AI-generated code slop, and `cloudaeye:security` to identify OWASP security vulnerabilities. Validate implementations against original tasks and requirements with `cloudaeye:check-task`, analyze architectural impact with `cloudaeye:review-arch`, and perform control-flow analysis with `cloudaeye:control-flow`. You can also assess PR risk using `cloudaeye:risk-score`, which considers bug history, code churn, and incident trends.

Go beyond code reviews with AI-powered development assistance. Ask questions across your codebase and multiple repositories using `cloudaeye:ask`, generate tests with `cloudaeye:add-tests`, explain tickets to help new hires understand their work with `cloudaeye:explain`, generate fix suggestions for review comments with `cloudaeye:implement`, and automatically generate docstrings with `cloudaeye:add-docs`.

For engineering teams, CloudAEye provides additional workflow automation, including PR triage with `cloudaeye:triage-prs`, intelligent reviewer assignment with `cloudaeye:assign-reviewer`, and automated PR checklist enforcement with `cloudaeye:check`. Enterprise teams can also deploy CloudAEye in a **self-hosted environment** with SSO/SAML support, maintaining control over their infrastructure and security requirements.

**Get started in minutes:** Install the plugin. Connect the MCP server using `/mcp`, then go to your Git repository and run `/cloudaeye:init`. CloudAEye will analyze your repository and build the context needed for intelligent code assistance. This may take 10-15 minutes to complete, depending on the size of the repository. Once initialization is complete, run `/cloudaeye:inspect` or `/cloudaeye:review` and let CloudAEye review your code directly from the coding agent.

The coding agent writes the code. CloudAEye helps you ship it with confidence.

## Commands

| Command | Purpose |
|---|---|
| `/cloudaeye:help` | List the commands, or show how to use one with its arguments, options and examples. |
| `/cloudaeye:init` | Connect the current repository to CloudAEye and choose the branch it is compared against. |
| `/cloudaeye:inspect` | Find bugs: logic errors, missed edge cases, invalid input, concurrency problems, broken signatures. Returns a verdict and numbered findings. |
| `/cloudaeye:security` | Find security issues in application code, LLMs, AI agents and MCP tools, including secrets in changed lines. |
| `/cloudaeye:review` | Bugs and security in one full review, before a significant pull request. |
| `/cloudaeye:ultrareview` | Every review of a change in one run: review (inspect + security), AI slop, the risk verdict, the PR checklist on a PR, architecture, control flow, and the task check when you name one. It opens with whether the change is approved for merge or needs a human review, suggests reviewers on a PR when it does, then a results table, what to do next and every command's full output. Each pass runs once, and anything already run on the same change is reused. |
| `/cloudaeye:describe` | Describe the change for a PR body or commit message. |
| `/cloudaeye:control-flow` | Before/after sequence diagrams of the calls the change added, removed or moved, and who in other repositories calls them. |
| `/cloudaeye:review-arch` | What the change does to the architecture: services, layers and dependencies, with findings and questions for a senior review. |
| `/cloudaeye:ask` | Ask about the change: what calls this, how it behaved before, where a pattern is used. |
| `/cloudaeye:check-task` | Check the change against a Jira ticket, GitHub issue or written spec: DONE or NOT DONE, with what is missing. |
| `/cloudaeye:check` | Run the repository's PR checklist on an open PR (`#412`) and post the report there. Replaces `check-pr`. |
| `/cloudaeye:implement` | Turn review findings into a fix plan: what to change, where, and what else it affects. |
| `/cloudaeye:slop-score` | How much careful reading a change needs: a score out of 100 from nine code-quality signals, with the findings. |
| `/cloudaeye:risk-score` | Whether an open PR needs a human reviewer, and why, from its files' history, its author's recent PRs and its AI slop. With no PR number it assesses your change before you push it. |
| `/cloudaeye:triage-prs` | Which PR to review next across every connected repository, and why. A note like "I have half an hour" steers it. Reads only. |
| `/cloudaeye:assign-reviewer` | Who should review an open PR, why, and what they should check. A note like "Tom is away" steers it. It requests the review from the recommended reviewer when they can review in the repository, and only suggests otherwise. |
| `/cloudaeye:create-owners` | Write `.OWNERS.md` files from git history: who writes each part of the code. Runs locally; never commits. |
| `/cloudaeye:config` | The team's settings, one question at a time, in a `.cloudaeye.config` at the repository's root or in any directory (it covers that directory and below): which checks ultrareview runs, the hard limits it may approve within, the most human reviewers it assigns and your ultrareview instructions; the review's severity floor and skipped paths; control-flow effort; triage OKRs. Every run also syncs your organisation's review rules into `.cloudaeye.rules`. Commit both; pull requests read them from the target branch. |
| `/cloudaeye:add-docs` | Generate docstrings for an open PR and post them as review suggestions. |
| `/cloudaeye:add-tests` | Generate unit tests for an open PR and post them as review suggestions. |
| `/cloudaeye:explain` | Explain a Jira or GitHub issue using the code it touches. |
| `/cloudaeye:create-issue` | File review findings as Jira tickets or GitHub issues. |
| `/cloudaeye:review-feedback` | Tell CloudAEye a review finding was wrong (`#3 why`) or useful (`--up`), for learning; `--create-rule` also saves a review rule from it. Learning needs Learning from Feedback on. |

None of them edits your code. `/cloudaeye:implement` returns a plan, and Claude applies it.

**What writes outside your machine:** `check` posts its report on the pull request, and `ultrareview` on a PR posts its whole report as one comment (edited in place when run again; reviewers are named, and requested only when your ultrareview human review policy auto-assigns reviewers); `add-docs`, `add-tests` and `create-issue` ask first; `review-feedback` records your vote on a finding (and, with `--create-rule`, saves a review rule for your organisation); `control-flow`, `review-arch` and `risk-score` post their card on a pull request and reply with a summary and its link (once per commit; the risk card is edited in place); `assign-reviewer` requests the review from the recommended reviewer when they can review in the repository, and from anyone else only when you name them; `explain` may comment on a Jira issue. `config` writes only `.cloudaeye.config` and `.cloudaeye.rules` in your working tree, and never commits them.

`/cloudaeye:help inspect` prints one command's full manual. It works offline, with no sign-in.

Always type `/cloudaeye:ultrareview` in full: a bare `/ultrareview` is Claude Code's own command. Asking about the same change twice costs nothing the second time: each command answers from what already ran on it, and a new change runs again.

## Typical workflows

With no argument a command reviews your **uncommitted changes**; with a pull-request number (`#412`) it reviews that **open pull request**.

### Before you commit

```text
/cloudaeye:inspect                  after each task — the quick bug pass
/cloudaeye:implement [1,3]          plan fixes for findings 1 and 3; Claude applies them
/cloudaeye:check-task PROJ-123      does the change do what the ticket asked?
/cloudaeye:review                   bugs and security in one pass, before opening the PR
/cloudaeye:ultrareview              every review at once, with a merge verdict and a results table
/cloudaeye:describe                 the PR body
```

### After you push

```text
/cloudaeye:review #412              the full review, on the pull request
/cloudaeye:ultrareview #412         the same on a PR, plus the checklist and reviewers; posted as one comment
/cloudaeye:risk-score #412          does it need a human reviewer, and why
/cloudaeye:assign-reviewer #412     who should review it; add a note like "Tom is away"
/cloudaeye:triage-prs               which PR to review next, and why
/cloudaeye:check #412               the hygiene checklist
/cloudaeye:add-docs #412            docstrings, posted as suggestions
```

The pull request must be open, merge into your integrated branch, not come from a fork, and change at most 50 files.

### Settings

`/cloudaeye:config` writes your team's settings to `.cloudaeye.config` and the review rules to `.cloudaeye.rules`, and syncs your organisation's rules from the console every time it runs. A repository with no settings file yet can start from the ultrareview settings saved in the console. Commit both files.

```markdown
## Ultrareview
### Checks
- Security: true
### Limits
- Risk score: 40/100
### Human review policy
- Max human reviewers to assign: 2
- Instructions: Changes under `services/payments/` always need two humans. Pull requests
  from the Platform team need one reviewer from outside the team.

## Review
### LLM
- LLM: your own
- Provider: openai
- Model: gpt-6.1-terra
```

- With neither file anywhere in the repository, every command uses CloudAEye's defaults with no rules.
- A file covers its own directory and everything below it; one further down wins, setting by setting. A change spanning several gets whatever asks for more review.
- Pull requests read the files from the target branch, so a pull request cannot loosen its own settings.
- Yes-or-no settings are `true` or `false`. The LLM settings are read from the top-level file only. With your own LLM, the API key can be named there as an environment variable (`$OPENAI_API_KEY`) or written as the key; the commands send it straight to CloudAEye and never print it. Left out, the key saved in the CloudAEye console is used.

### Reviewer model options

`review`, `inspect`, `security` and `ultrareview` take `--model`, `--model-provider` and `--invert-model true|false` for one run, e.g. `/cloudaeye:inspect --model gpt`. An option you leave out comes from the LLM settings in `.cloudaeye.config`, then from your organisation's console.

Every command in full: the [User Guide](https://docs.cloudaeye.com/user-guide/mcp/usage-guide.html).

## Install

```text
/plugin install cloudaeye --marketplace CloudAEye/cloudaeye-plugin
```

On Claude Code older than 2.1.275, add the marketplace first:

```text
/plugin marketplace add CloudAEye/cloudaeye-plugin
/plugin install cloudaeye
```

Restart the coding agent so the MCP server connects.

The commands run in a terminal coding agent (Claude Code, Cursor, Codex) opened in a Git repository, because they read your changes with `git` and run the plugin's scripts with Bash and Python.

**Cursor:** install through Cursor's [plugin flow](https://cursor.com/docs/plugins) and authenticate the CloudAEye MCP connection. It needs Node.js for the `mcp-remote` bridge, plus Git, Python, Bash and curl (Git Bash on Windows).

## Authenticate

1. Run `/mcp` in the coding agent.
2. Select CloudAEye and choose **Authenticate**.
3. Complete sign-in in the browser.

Claude Code/Codex/Cursor stores and refreshes the credentials.

## Initialize a Repository 

1. cd to your Git repository.
2. Run `/cloudaeye:init` in the coding agent.

The vectorization may take 10-15 minutes to complete. 

## Update

```text
claude plugin update cloudaeye@cloudaeye
```

Then start a new session (or run `/reload-plugins` in a terminal). Auto-update is off by default for marketplaces other than Anthropic's; turn it on under `/plugin` → **Marketplaces** → `cloudaeye`. Updating does not sign you out. `claude plugin list` shows your version.

## Self-hosted server

The server address is a plugin setting, **Review server URL**, which defaults to `https://api.cloudaeye.com/mcp`. To use your own OAuth-enabled CloudAEye server, set it when you install:

```text
claude plugin install cloudaeye@cloudaeye --config url=https://<your-host>/mcp
```

or later with `/plugin configure cloudaeye@cloudaeye`, then start a new session. The `CLOUDAEYE_URL` environment variable is no longer read. In Cursor, change the URL in `cursor/mcp.json`.

## What leaves your machine

- Commands on your changes upload a `git diff` (new files included), taken through a temporary copy of git's index, so your own index is never changed. A gitignored `.cloudaeye/` folder holds the session's diff, and the upload token stays in a private temporary file.
- Long reports (`review-arch`, `control-flow`, `risk-score`, `slop-score`, `ultrareview`) print a short version in the terminal and save the whole report, diagrams included, to `.cloudaeye/reports/<command>.md`. The file is downloaded by the plugin's script and never passes through the model.
- Review commands (`inspect`, `security`, `review`, `ultrareview`) and `check-task` on your changes also send a short summary of the change, which Claude writes from your session: what was changed and why. It tells the reviewer what the change is for. Claude says when it sends one, and shows you the text if you ask. On a pull request they use the pull request's own title and description instead. `describe` sends your original task request, and `ask` may send a short note on your edit.
- Pull-request commands (`#412`), `triage-prs` and `assign-reviewer` upload no code: CloudAEye reads GitHub itself.
- `create-owners` runs locally and sends nothing.
- `risk-score` and `ultrareview` on your working tree send your GitHub login as the change's author. The script reads it with `gh api user` when the GitHub CLI is signed in, or from a `users.noreply.github.com` commit email, and sends nothing when neither gives one.
- When your `.cloudaeye.config` names your own LLM API key (written in the file or as an environment variable such as `$OPENAI_API_KEY`), the commands read it and send it to CloudAEye over HTTPS, outside the conversation. CloudAEye stores it encrypted with your session and stops using it after 24 hours, and it is never printed. Left out, the key saved in the CloudAEye console is used.
- `config` reads your organisation's review rules and ultrareview settings from CloudAEye. It writes only `.cloudaeye.config` and `.cloudaeye.rules` in your working tree.
- Everything goes to the CloudAEye server the plugin is set to (`https://api.cloudaeye.com/mcp` by default). The scripts contact no other host, except GitHub through `gh` for your login as described above.

Sign-in needs an interactive client, so unattended CI is not supported yet.

## Privacy

How CloudAEye handles your data: [Plugin privacy policy](https://github.com/CloudAEye/cloudaeye-plugin/blob/main/claude-marketplace/PRIVACY.md) · [Website privacy policy](https://www.cloudaeye.com/privacy-policy.html) · [Terms](https://www.cloudaeye.com/terms.html). Questions: support@cloudaeye.com.

## License

MIT. See [LICENSE](LICENSE). The plugin is a client of the CloudAEye service, whose use is governed by the terms above.

## Troubleshooting

| Symptom | Fix |
|---|---|
| CloudAEye shows **Needs authentication** | Open `/mcp` and choose **Authenticate** |
| A command or its tool is missing | Update the plugin, then start a new session — see [Update](#update) |
| `upload_http=401` | The upload grant is missing or belongs to another session |
| `upload_http=000` | Check network access and the server URL |
| `cloudaeye_error=insecure_url` | Use HTTPS, except for localhost |
| `base_source=head` | Connect the repository integration so the configured branch is used |
| `cloudaeye_error=python_not_found` | Install Python 3 and make sure `python`, `python3` or `py` runs it |
| A command asks to approve a shell step | Update the plugin: every shell step is one pre-approved `scripts/cae` command |

## Layout

```text
.claude-plugin/plugin.json        plugin manifest
.cursor-plugin/, cursor/          the Cursor plugin
.mcp.json                         MCP server registration
skills/<verb>/SKILL.md            the commands, including help
scripts/cae                       the one shell command every skill runs (finds Python, runs cloudaeye_cli.py)
scripts/                          its steps: repository detection, the upload, saving a report, the settings files, .OWNERS.md from git blame
resources/config/                 the templates a new .cloudaeye.config and .cloudaeye.rules start from
resources/skills/                 instructions a skill reads only when it needs them
tests/                            the tests of both editions (python -m pytest tests; needs git)
claude-marketplace/               the edition in Anthropic's plugin directory: no scripts, a fixed server address
```

Everything above `claude-marketplace/` is the plugin this README describes, installed from CloudAEye's
marketplace. `claude-marketplace/` is a second edition of the same commands, the one Anthropic's
plugin directory lists; Claude Code never loads it from here. See [CONTRIBUTING.md](CONTRIBUTING.md).

Adding a command: add it to the Commands table above (help reads it), to `claude-marketplace/`, and to the documentation's Skills & Commands and User Guide pages.
