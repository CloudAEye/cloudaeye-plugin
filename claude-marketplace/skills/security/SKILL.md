---
name: security
description: Security review of the uncommitted changes in this repo, of one file or directory of them, or of an open GitHub pull request given its number — OWASP-style application security plus the LLM, AI-agent and MCP surfaces, secrets leaked on the changed lines, and known vulnerabilities in the dependency versions the change brings in. Uploads the change and a short summary of it to CloudAEye, which runs the review (a pull request is read from GitHub instead). Reports findings with file, line and severity; it never edits code on its own.
disable-model-invocation: true
argument-hint: "[path | #PR] [--critical] [--model MODEL] [--model-provider PROVIDER] [--invert-model true|false]"
allowed-tools: Read, Grep, Glob, LS
---

## Queued Result

Submit the analysis once. An answer without `job_id` is the response itself
(report `status: error` and stop). With a `job_id`, call
`mcp__plugin_cloudaeye_cloudaeye__get_job_result(job_id, wait_seconds=110, since=<last progress_id>, report="review")`
again and again, with no pause, while `status` is `queued`, `running` or
`retrying`. The server keeps each call open while the job runs.

- Right before submitting, print:
  `⏳ CloudAEye is checking your change for security problems. This can take a few minutes; progress shows below.`
- Print `⏳ ` + `message` each time `progress_id` changes, exactly as given, one line
  each. Job ids stay out of these lines; the last item below says when to give one.
- On `completed`, print `✅ CloudAEye finished.` and use its `result` as **the response** below, keeping the
  tool's fields. An inner `status: error` is a refusal, not a clean result.
- If the answer carries `next_run`, end with the heading
  `**To get more from the next run**` and each entry as a bullet, exactly as given.
- Stop after 150 calls or 30 minutes and say the job is still running, with its
  id. On `failed` or `error`, report it and stop. Never submit again to check
  progress, and finish the job before any edit, upload or other command on the
  same session.

## When to run

The user typed `/cloudaeye:security`; it never starts on its own. It runs the security prompts alone: `/cloudaeye:inspect` runs bugs only, and `/cloudaeye:review` runs both.

## What the user typed

| Argument | What to do |
|---|---|
| *none* | The working tree: every uncommitted change. Go straight to **Steps**. |
| `#405`, or bare digits like `405` | A pull request. First read `${CLAUDE_PLUGIN_ROOT}/resources/skills/pull-request-run.md`, and follow it where it differs from the steps. |
| a path: `src/auth/login.ts`, `src/auth/` | Only the changes under it. First read `${CLAUDE_PLUGIN_ROOT}/resources/skills/scoped-run.md`. |
| `--critical` `--high` `--medium` `--low`, `--model`, `--model-provider`, `--invert-model` | First read `${CLAUDE_PLUGIN_ROOT}/resources/skills/review-flags.md`. These combine with any row above. |

Digits mean a pull request; a directory named `405` is written `./405`. Read the guides the
arguments call for, in one turn, before step 1.

## Steps

1. Set up the session.

   Find the repository with this one read-only command. This skill runs no script, so Claude Code
   asks before the first run of a command it has not been allowed:

   ```bash
   git rev-parse --show-toplevel HEAD --abbrev-ref HEAD && git remote get-url origin
   ```

   It prints four lines: `TOP` (the repository's folder), `HEAD`, `BRANCH` and `ORIGIN`. An error
   (not a Git repository, no `origin` remote): stop and say CloudAEye needs a Git repository with a
   GitHub, GitLab or Bitbucket remote.

   Then call `mcp__plugin_cloudaeye_cloudaeye__start_session` with `repo_url` = `ORIGIN`, `provider`
   (`github` for github.com, `bitbucket` for bitbucket.org, `gitlab` for a GitLab host), `branch` =
   `BRANCH` and `head` = `HEAD`, and keep the answer as `SESSION`; its `session_id` is the one every
   later call takes. In the same turn, Glob `**/.cloudaeye.config` and `**/.cloudaeye.rules` with `TOP` as
   the path: they are `SETTINGS_FILES`, each a path relative to `TOP`.

   - `SESSION.gate` is `repository`: the repository is not connected to CloudAEye yet. Read
     `${CLAUDE_PLUGIN_ROOT}/resources/skills/connect-repository.md` and follow it.
   - The tool is unavailable, or `status` is `error`: stop and tell the user to authenticate CloudAEye through `/mcp`.

   Upload the change with this one command, writing in `<TARGET>` (`SESSION.target_branch`),
   `<UPLOAD_URL>` and `<UPLOAD_TOKEN>` from `SESSION`, and one `-F 'settings_file=@<path>;filename=<path>'` for each of
   `SETTINGS_FILES`, at the end. It writes only under `.cloudaeye/`
   (which ignores itself) and leaves your git index as it was. It runs in `TOP`: when that is not
   the folder Claude Code is working in, put `cd '<TOP>' && ` in front of it. When `SESSION.target_branch` is
   empty, or the command stops at a `git` error before the upload runs, read `${CLAUDE_PLUGIN_ROOT}/resources/skills/no-target-branch.md`
   instead.

   ```bash
   git -c credential.helper= -c core.askPass=echo fetch -q origin '<TARGET>'; mkdir -p .cloudaeye && echo '*' | tee .cloudaeye/.gitignore && printf 'url = "%s"\nheader = "X-Upload-Token:%s"\n' '<UPLOAD_URL>' '<UPLOAD_TOKEN>' | tee .cloudaeye/upload.curl && git rev-parse --git-path index | xargs -I{} cp -p {} .cloudaeye/index && export GIT_INDEX_FILE=.cloudaeye/index && git add -N . && git diff --merge-base 'origin/<TARGET>' --output=.cloudaeye/session.diff -- . && git merge-base HEAD 'origin/<TARGET>' | curl -sS --fail-with-body -K .cloudaeye/upload.curl -F 'base_sha=<-' -F 'file=@.cloudaeye/session.diff' -F 'settings=review'
   ```

   It prints the upload's settings file, then the server's answer as JSON. Never print the upload token: it is a credential, like a password.
   An upload error (`(22)` and a message): the diff never reached the server. Stop; otherwise a stale result can look clean.

   | what came back | what to do with it |
   |---|---|
   | `diff_files` is `0` | Nothing pending — report "nothing to review" and stop. |
   | `settings` | The team's settings that apply to this change (`SETTINGS`). Read `${CLAUDE_PLUGIN_ROOT}/resources/skills/review-settings.md` and follow it. With no `settings`, none apply and nothing changes. |
   | `changed_files` | The changed paths (up to 20, `more_files` beyond). Take a file list from here, never from a git command of your own. |

   **Say which baseline applied**, in one short line with no code
   formatting: *Baseline: <TARGET> at its fork point.* When the command printed a `git fetch` error first,
   `<TARGET>` could not be updated from the remote: say *Baseline: this clone's copy of <TARGET>, which
   could not be updated, at its fork point.* Every degraded run still produces output that looks correct, so silence
   about it is the one failure mode that misleads.

2. Write a one-paragraph intent summary.

   **The same change as last time** (the upload answered `diff_unchanged: true`): **write no intent and pass none.** The session keeps the one this change was reviewed with, so the same command with the same options is answered from what was stored, in seconds and at no cost; a new paragraph, however close, reads as a new instruction and runs the whole review again. The one exception: the user asked you to leave a flagged finding alone, or to look at something else this time — then write a new intent that says so.

   **Otherwise** describe **the code change you just made in this round of edits**, with the security-relevant surface named explicitly — which inputs are now trusted, what the new code authenticates or authorizes, what it serializes, logs, or passes to a shell/query/prompt. The planner uses this verbatim to decide which of the security report types to attach to which files. Intent is also the **only** mechanism for telling the reviewer to leave a previously-flagged issue alone; if the user has accepted a risk, say so here in plain words: the line before the call (step 3) names it to them.
   - **Do not read the diff to write this.** No `cat .cloudaeye/session.diff`, no `git diff`. You made these edits — the intent comes from your own working context, and the server is what analyses the diff. If you genuinely did not make the changes (a resumed session, or the user edited by hand), say so in the intent, and take the file list from the upload's `changed_files` — never run a git command for it, and never read the diff.
3. Call CloudAEye's `inspect_diff` MCP tool (`mcp__plugin_cloudaeye_cloudaeye__inspect_diff`, Claude Code asks before its first use) with:
   - `session_id`: `SESSION.session_id`
   - `intent`: the summary from step 2; left out altogether for the same change as last time. **When you send one, print this line in a message of its own before the call:** *Sending CloudAEye a short summary of this change.* When the summary asks the reviewer to leave a finding or risk alone, add *It asks the reviewer to leave <that finding or risk> alone.* Show its full text if the user asks.
   - `profile`: `"security"` — **always this value from this skill.**
   - whatever a guide you ran, or the `settings-guide:`, told you to pass: `min_severity`, `review_model`, `model_provider`, `invert_model`, `rules`, `context.scope_path`. Pass none of them otherwise; never default to a floor or a model nobody asked for.
   - `findings_policy`: **always.** `SETTINGS.findings` when the settings guide gave you one, else `{}`: the server lays it over the console's Posted comments setting, the team's choice of which findings to show. With a severity option, also set its `min_severity` to that level.
   - `context`: on a pull-request run, only `pr_title` / `pr_description`; on a working-tree run, nothing beyond what a guide named. Do not pass `review_config` or `report_types`; either one overrides the profile.

   You do **not** need to read the changed source files yourself before calling — the server has the post-edit contents staged and examines them with its own tooling.
4. Report the response to the user:
   - **First: `verdict` is `error`, or the response carries a `degraded` block.** The review ran with no post-edit source staged, so every prompt saw an empty file and the secret scan never picked a detector (`secret_scan.detector: "none"` is the tell). **Report it as a failed run and stop, and never call it clean: its findings come from a review that saw no code. If the user asks for them anyway, show them with that warning.** `degraded.cause` names the upstream reason when there is one; `context_refresh.status` of `skipped`/`failed` carries it verbatim, and an expired GitHub installation token is the usual culprit. The server does not cache a degraded run, so re-running once the cause is fixed gives a real review.
   - The `verdict` (`approve` / `request_changes`).
   - When the result carries `cached: true`, say in one line that this is the stored review of the same change. Without it, this review ran now: `diff_unchanged` on the upload says only that the diff was the same.
   - **Lead with what came back**, and keep what ran to a short summary: the baseline line and the findings say it. If the user asks about the rest (report types with no findings, timings, file counts, the detectors that ran), answer from the response in full. A diagnostic field the response *does* carry is there because it changes what the result means — those you report.
   - Every finding, grouped by `report_type`, with file, line, fix priority (`fix_priority_label`), severity (`severity_label`), and message. Keep the report-type grouping — "application security", "LLM/agent security", and "leaked secret" are different audiences and different fixes. Put `SECRET_REPORT` findings **first**: a committed credential is the one finding here with a clock on it.
   - **Print each finding with its `n`, exactly as the server numbered it** — `1.`, `2.`, `3.` — and never renumber. That number is how the user names the findings to fix, and the server keeps the same numbers for this review, so a list you renumbered would point at the wrong finding.
   - One line saying the list follows your team's choice of which findings to show: the Posted comments setting in the CloudAEye console, and the `Findings shown` settings of `.cloudaeye.config` when it has them. Findings outside that choice are not listed. If the user asks to see every finding, run step 3 again with `findings_policy` set to `{"fix_priority": ["Urgent", "Important", "Recommended", "Optional"], "min_severity": "info", "category": ["all"]}`, which shows them all, and say first that this runs the review again, which may cost another review.
   - When the response carries `secret_scan.detector == "regex-scanner"`, say so in one line, whatever the secret result: gitleaks isn't installed on the server, so only prefixed tokens were checked, not high-entropy strings. With gitleaks the scan covered both; name the detector if the user asks.
   - If there are findings, ask which (if any) to fix, and say they can answer with the numbers, such as "1 and 3". Do not start editing until the user replies.

## Notes

- Submit analysis once, resolve its response using **Queued Result**, report the output, then stop. No fix-and-retry loop inside the skill.
- **What it runs:** application security (injection, auth and access control, sensitive data, deserialization, misconfiguration, XXE); the LLM, AI-agent and MCP security surfaces, attached server-side only to files with matching evidence, so a repository with none of that code pays nothing for them; known vulnerabilities in the dependency versions the change brings in; and hardcoded credentials on the changed lines. A secret's finding never repeats its value; the changed lines reach the review's model like any other code.
- Bug-only categories (performance, dead imports, duplicate code) do **not** run here. For bugs and security in one pass, use `/cloudaeye:review`.
- Pre-commit only: the diff is `git diff` against the fork point. Committing moves `HEAD`; the review session persists and its recorded `head` is refreshed on the next call.
- A clean `approve` means no finding cleared the reviewer's confidence bar on the changed lines — it is not a security audit of the whole repo. Say so if the user reads it as one.
- If `inspect_diff` is unavailable (MCP not connected), warn the user and skip.
