# CloudAEye Plugin

**Bug and security review of your code changes, in Claude Code.**

Coding agents write code faster than teams can check it. CloudAEye reviews your change before you commit it, or an open pull request, and returns numbered findings with the file, the line and how severe each one is. In an independent open-source benchmark of AI code review tools, CloudAEye ranked #1 with a 66.7% F1 score, outperforming 20 other tools evaluated ([see the results](https://www.cloudaeye.com/products/code-review/benchmark-2026/)). You can start free, with no credit card: see [Plans](#plans).

CloudAEye reviews against its picture of the whole repository, not only the diff: a changed function's callers, the definitions it relies on, and code in files the change never touched. None of the commands edits your code. You choose which findings to fix, and Claude fixes them.

## Commands

| Command | Purpose |
|---|---|
| `/cloudaeye:init` | Connect the current repository to CloudAEye and choose the branch your changes are compared against. Run it once per repository. |
| `/cloudaeye:inspect` | Find bugs: logic errors, missed edge cases, invalid input, concurrency problems, broken signatures. Returns a verdict and numbered findings. The quick pass after each coding task. |
| `/cloudaeye:security` | Find security issues in application code (OWASP), in LLM, AI-agent and MCP code, secrets on the changed lines, and known vulnerabilities in the dependency versions the change brings in. |
| `/cloudaeye:review` | Bugs and security in one full review, before a significant pull request. |

- Each command runs only when you type it. Claude never starts one on its own.
- With no argument, a review covers your **uncommitted changes**.
- With a path (`/cloudaeye:review src/auth/`), it reviews only the changes under that path.
- With a pull-request number (`/cloudaeye:review #412`), it reviews that **open GitHub pull request**. The pull request must merge into your connected branch, must not come from a fork, and can change at most 50 files.
- `--critical`, `--high`, `--medium` or `--low` reports only findings at or above that severity.
- Reviewing the same change again, with the same options, costs nothing.

## Get started

1. **Install the plugin** in Claude Code from Anthropic's plugin directory: run `/plugin`, find **CloudAEye** under **Discover**, install it, and restart Claude Code.
2. **Sign in.** Run `/mcp`, select CloudAEye, choose **Authenticate** and finish in the browser. No account yet? [Sign up](https://console.cloudaeye.com/auth/sign-up) with a work email address, or with GitHub or LinkedIn. Signing up by email, Google or Microsoft does not accept personal addresses such as Gmail or Outlook. Claude Code keeps you signed in.
3. **Connect your repository.** In your Git repository, run `/cloudaeye:init`. It asks which branch your changes are compared against, and may send you to the CloudAEye console to finish connecting. CloudAEye then builds its picture of the code, which takes 10–15 minutes depending on the repository's size.
4. **Review.** Run `/cloudaeye:inspect` after each coding task, `/cloudaeye:security` when a change touches security, or `/cloudaeye:review` before you open a pull request.

The commands run in Claude Code opened in a Git repository with a GitHub, GitLab or Bitbucket remote. They need Git 2.30 or newer (on Windows, Git for Windows provides it, and the Bash the commands run in).

**Claude Code asks before each new step, the first time.** The commands bring no script of their own: they run the `git` and `curl` commands written in them. A command finds your repository with a read-only `git` command, and a review of uncommitted changes uploads them with one command line that Claude Code shows you before it runs. Approve each when it is asked, or choose **Yes, and don't ask again** so Claude Code stops asking for it.

## Plans

A new account starts with a 14-day trial of every command. After it, the Free plan keeps `/cloudaeye:inspect` and `/cloudaeye:review` for one user, with 50 credits a month; a review uses one credit. `/cloudaeye:security`, and GitLab and Bitbucket repositories, need the Pro plan. [What each plan includes](https://docs.cloudaeye.com/free-tier.html).

## Team settings

If your repository has `.cloudaeye.config` or `.cloudaeye.rules` files, the reviews apply them: which findings are shown, paths that are never reviewed, your team's review rules, and the model. A file covers its own directory and everything below it. A pull request reads them from its target branch, so it cannot loosen its own settings. With neither file, CloudAEye's defaults apply, and the Posted comments setting in the CloudAEye console decides which findings are shown. Each review says that its list follows these settings.

## What leaves your machine

- A review of your uncommitted changes uploads their `git diff` to `https://api.cloudaeye.com/mcp`. New files are included unless git ignores them, so a file such as `.env` goes too if your `.gitignore` does not list it. The diff is taken through a copy of git's index, so your own index is never changed.
- Before the upload, the command fetches the branch your change is compared against from your repository's own Git remote. It turns off git's stored credentials for that fetch so it never asks for them; when the fetch fails, Claude says the comparison used this clone's copy of the branch.
- A gitignored `.cloudaeye/` folder in your repository keeps the diff, the copy of git's index, and `upload.curl`, which holds the upload's address and its write-only token for this session. The next review replaces them. You can delete the folder at any time.
- When it reviews uncommitted changes that are new since the last review, Claude also sends a short summary of the change, which it writes from your Claude Code session: what was changed and why, what it touches that matters for security, and any finding or risk you asked the review to leave alone. It tells the reviewer what the change is for. Claude says when it sends one, and shows you the text if you ask. A pull-request review uses the pull request's own title and description instead.
- To start a review, a command sends your repository's remote address, the current branch and its commit, and the commit your change is compared against. `/cloudaeye:init` sends the remote address and the branch you choose to compare against.
- Each review also sends the options you gave it (a path, a pull-request number, a severity, a model) and what your team's settings files set.
- Your `.cloudaeye.config` and `.cloudaeye.rules` files, when there are any, go with the change so CloudAEye can apply your team's settings. They are not stored.
- A pull-request review (`#412`) uploads no code: CloudAEye reads the pull request from GitHub itself.
- CloudAEye reviews the code with an AI model provider; the [privacy policy](PRIVACY.md#ai-model-providers) says how that provider is chosen.
- The plugin never asks for, reads or sends a credential of yours. To review with your own LLM, on a plan that includes it, save your provider's API key in the CloudAEye console (Settings → LLM → Bring your own LLM). The plugin never asks for a key, reads one or sends one.
- The commands contact no host but `api.cloudaeye.com` and your repository's own Git remote.
- When a change reviewed by `/cloudaeye:security` or `/cloudaeye:review` moves a dependency to another version, the CloudAEye service looks up that package's name and version in [OSV.dev](https://osv.dev), the public vulnerability database. It sends no code there.
- The commands post nothing anywhere: no pull-request comment, no review request, no ticket. Findings are shown to you in Claude Code. The progress lines and the advice for the next run come from the CloudAEye service, and Claude shows them as sent.
- `/cloudaeye:init` turns on CloudAEye code review for the repository in your CloudAEye account, as connecting it in the console does. After that, anyone who can comment on a pull request there can ask CloudAEye's app for a review by commenting `@cloudaeye /review`, and the app comments its findings on that pull request. If Auto Review is turned on in the console, the app also reviews each new pull request without being asked.

Sign-in needs an interactive client, so unattended CI is not supported yet.

## Update

Plugins from Anthropic's directory update with Claude Code's own updates. Then start a new session, or run `/reload-plugins`. Updating does not sign you out.

## Troubleshooting

- **CloudAEye shows "Needs authentication":** open `/mcp` and choose **Authenticate**.
- **A command or its tool is missing:** update the plugin, then start a new session.
- **The upload fails with error 22 and `invalid upload token`:** the upload grant belongs to another session. Run the command again.
- **The upload fails with error 6 or 7:** check network access.
- **The review says the repository isn't connected:** run `/cloudaeye:init` in it, then run the review again.
- **The review says CloudAEye hasn't mapped the repository yet:** it is still building its picture of the code after `/cloudaeye:init`. Run the review again in a few minutes.
- **The review says it used your last commit as its baseline:** your clone has no `origin/<connected branch>`. Make sure the connected branch exists on your remote and in your clone.
- **`error: unknown option 'merge-base'`:** update Git to 2.30 or newer.

More about CloudAEye, including its other commands and self-hosted servers, is in the [User Guide](https://docs.cloudaeye.com/user-guide/mcp/usage-guide.html).

## Privacy

How CloudAEye handles your data: [Plugin privacy policy](https://github.com/CloudAEye/cloudaeye-claude-plugin/blob/main/PRIVACY.md) · [Website privacy policy](https://www.cloudaeye.com/privacy-policy.html) · [Terms](https://www.cloudaeye.com/terms.html). Questions: support@cloudaeye.com.

## License

MIT. See [LICENSE](LICENSE). The plugin is a client of the CloudAEye service, whose use is governed by the terms above.
