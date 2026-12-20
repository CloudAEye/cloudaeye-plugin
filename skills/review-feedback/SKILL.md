---
name: review-feedback
description: Tell CloudAEye whether a finding from the last review was right. Give the finding's number and, optionally, why. By default it records a thumbs down for learning; --up records a thumbs up; --create-rule also turns the finding and your comment into a review rule. It never edits code.
when_to_use: Use after /cloudaeye:inspect, /cloudaeye:security or /cloudaeye:review, when the user says a finding was wrong, noisy or useful, or wants CloudAEye to stop (or keep) raising something like it — "number 3 is a false positive", "good catch on 2", "don't flag this pattern again".
argument-hint: "<#N> [feedback comment] [--up] [--create-rule]"
allowed-tools: ["Bash(sh ${CLAUDE_PLUGIN_ROOT}/scripts/cae *)", "mcp__plugin_cloudaeye_cloudaeye__initialize_repository", "mcp__cloudaeye__initialize_repository", "mcp__plugin_cloudaeye_cloudaeye__start_session", "mcp__cloudaeye__start_session", "mcp__plugin_cloudaeye_cloudaeye__review_feedback", "mcp__cloudaeye__review_feedback"]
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

   Run exactly this one command, alone in its Bash call (that is what lets it run without asking the user for permission):

   ```bash
   sh ${CLAUDE_PLUGIN_ROOT}/scripts/cae start
   ```

   Its first line is JSON. Call `mcp__plugin_cloudaeye_cloudaeye__start_session` with every field of that line, unchanged, and keep the answer as `SESSION`; its `session_id` is the one every later call takes.

   - `SESSION.gate` is `repository`: the repository is not connected to CloudAEye yet. Run `sh ${CLAUDE_PLUGIN_ROOT}/scripts/cae guide connect-repository` and follow it.
   - The tool is unavailable, or `status` is `error`: stop and tell the user to authenticate CloudAEye through `/mcp`.
   - `SESSION.upload_needed` is `false`: the server already has this exact change. Skip the upload.
   - Otherwise upload the change: exactly this one command, alone in its Bash call, with `SESSION` as JSON inside single quotes. The script checks the values itself and never prints a token.

     ```bash
     sh ${CLAUDE_PLUGIN_ROOT}/scripts/cae upload '<SESSION as JSON>'
     ```

   Read the summary lines — the upload's when it ran, the first command's when it was skipped — and don't re-derive them:

   | output | what to do with it |
   |---|---|
   | `cloudaeye_error=…` | Stop and report it. Never print `upload_token` or `key_token`. |
   | `diff_bytes=0` | Nothing pending. Say so and stop: the review being rated was of changes that are no longer pending, so there is nothing in this session to rate. If the user committed since the review, say that too. |
   | `base_source=fork_point` | The right baseline. Say it in one short line and nothing more, with no code formatting: *Baseline: <branch> at its fork point.* Nothing more: `base_age` is how old <branch>'s newest commit is, not the fork point, and on a quiet repository an old one means nothing newer exists. |
   | `base_source=head` | Degraded: only working-tree edits are in the diff. Say so. If `SESSION` carries `setup_required`, report its `reason` and `remedy` as written. If you mention `target_branch_error`, leave out the internal record id it contains. |
   | `upload_http=` not `200` | The diff never reached the server. Stop; otherwise a stale result can look clean. |

   **Which baseline applied must reach the user.** Every degradation still produces output that looks correct, so silence about it is the one failure mode that misleads.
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
