---
name: review-feedback
description: Tell CloudAEye whether a finding from the last review was right. Give the finding's number and, optionally, why. By default it records a thumbs down for learning; --up records a thumbs up; --create-rule also turns the finding and your comment into a review rule. It never edits code.
when_to_use: Use after /cloudaeye:inspect, /cloudaeye:security or /cloudaeye:review, when the user says a finding was wrong, noisy or useful, or wants CloudAEye to stop (or keep) raising something like it — "number 3 is a false positive", "good catch on 2", "don't flag this pattern again".
argument-hint: "<#N> [feedback comment] [--up] [--create-rule]"
allowed-tools: Read, Grep, Glob, LS
---

## Direct Result

`review_feedback` answers directly. It is not queued: do not poll for it or
expect a job ID. If the review it rates is still queued, running or retrying,
finish polling that job first.

## What this is

A vote on one finding of the **last review in this session**, for the
organisation's learning. It changes nothing about the review already shown. It
costs nothing.

- No flag: a thumbs down (the finding was wrong or not useful).
- `--up`: a thumbs up (the finding was right and useful).
- `--create-rule`: also draft a review rule from the finding and the comment,
  and save it as an active rule for this repository.

## Arguments

| Argument | Meaning |
|---|---|
| `#N` or `N` | **Required.** The number the review printed beside the finding, the same numbers `/cloudaeye:implement [1,3]` takes. |
| everything else | The comment: what the user said about the finding. Pass it **verbatim**, with no summary, rewrite or added reasoning. Optional. |
| `--up` | Thumbs up instead of thumbs down. Removed from the comment. |
| `--create-rule` | Also save a rule drafted from the finding and the comment. Removed from the comment. |

Examples: `/cloudaeye:review-feedback #3 this is a test fixture, not real code`,
`/cloudaeye:review-feedback 2 --up`, `/cloudaeye:review-feedback #1 we validate upstream --create-rule`.

If there is **no number**, tell the user to pass one from the last review (for
example `/cloudaeye:review-feedback #2 not a bug here`) and stop. Do not guess
which finding they mean, do not pick the first, and do not call any tool.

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
   later call takes.

   - `SESSION.gate` is `repository`: the repository is not connected to CloudAEye yet. Read
     `${CLAUDE_PLUGIN_ROOT}/resources/skills/connect-repository.md` and follow it.
   - The tool is unavailable, or `status` is `error`: stop and tell the user to authenticate CloudAEye through `/mcp`.

   Upload the change with this one command, writing in `<TARGET>` (`SESSION.target_branch`),
   `<UPLOAD_URL>` and `<UPLOAD_TOKEN>` from `SESSION`. It writes only under `.cloudaeye/`
   (which ignores itself) and leaves your git index as it was. It runs in `TOP`: when that is not
   the folder Claude Code is working in, put `cd '<TOP>' && ` in front of it. When `SESSION.target_branch` is
   empty, or the command stops at a `git` error before the upload runs, read `${CLAUDE_PLUGIN_ROOT}/resources/skills/no-target-branch.md`
   instead.

   ```bash
   git -c credential.helper= -c core.askPass=echo fetch -q origin '<TARGET>' 2>/dev/null; mkdir -p .cloudaeye && echo '*' | tee .cloudaeye/.gitignore && printf 'url = "%s"\nheader = "X-Upload-Token:%s"\n' '<UPLOAD_URL>' '<UPLOAD_TOKEN>' | tee .cloudaeye/upload.curl && git rev-parse --git-path index | xargs -I{} cp -p {} .cloudaeye/index && export GIT_INDEX_FILE=.cloudaeye/index && git add -N . && git diff --merge-base 'origin/<TARGET>' --output=.cloudaeye/session.diff -- . && git merge-base HEAD 'origin/<TARGET>' | curl -sS --fail-with-body -K .cloudaeye/upload.curl -F 'base_sha=<-' -F 'file=@.cloudaeye/session.diff'
   ```

   It prints the upload's settings file, then the server's answer as JSON. Never print the upload token.
   An upload error (`(22)` and a message): the diff never reached the server. Stop; otherwise a stale result can look clean.

   | what came back | what to do with it |
   |---|---|
   | `diff_files` is `0` | Nothing pending. Say so and stop: the review being rated was of changes that are no longer pending, so there is nothing in this session to rate. If the user committed since the review, say that too. |
   | `changed_files` | The changed paths (up to 20, `more_files` beyond). Take a file list from here, never from a git command of your own. |

   **Say which baseline applied**, in one short line and nothing more, with no code
   formatting: *Baseline: <TARGET> at its fork point.* Every degraded run still produces output that looks correct, so silence
   about it is the one failure mode that misleads.
2. Call `mcp__plugin_cloudaeye_cloudaeye__review_feedback` with:
   - `session_id`: `SESSION.session_id`
   - `finding`: the number as an integer
   - `comment`: the rest of what the user wrote, verbatim (`""` when there is none)
   - `vote`: `"up"` with `--up`, otherwise `"down"`
   - `create_rule`: `true` with `--create-rule`, otherwise `false`

   Do not send the finding's text: the server reads its own saved report, so the
   same number is the same finding `implement` would plan. Never renumber a list.
3. Report the result.
   - **`status: error`** — print `error` as written. For a number that does not
     exist it names the valid range: stop and say so, do not retry another
     number on the user's behalf. `no review has been saved` means run
     `/cloudaeye:inspect`, `/cloudaeye:security` or `/cloudaeye:review` first.
   - **`status: partial`** — one half did not happen. When `vote_recorded` is
     `false`, the finding is not one CloudAEye learns from (a leaked secret, for
     example): no vote was recorded but the rule was saved, so say both and print
     `error`. Otherwise the vote was recorded but the rule was not: say both
     halves, and print `error`.
   - **`status: ok`** — one line confirming the vote: `👍` or `👎` recorded on
     finding N, with its `title` and `path`.
   - When `rule` is present, print its `text` as written and where to change
     it: it is an active rule, which can be edited or switched off at
     `console_rules_url`.
   - End with one line: votes only change later reviews when **Learning from
     Feedback** is on, in the console Settings or in `.cloudaeye.config`.

## Notes

- **A vote is not a fix and does not close the finding.** To fix it, use `/cloudaeye:implement`.
- **Voting again on the same finding replaces the earlier vote.**
- `--create-rule` saves a rule for the whole organisation's reviews of this repository. Say that if the user seems unsure; do not ask before running a command they typed.
- If `review_feedback` is unavailable (MCP not connected), warn the user and skip.
