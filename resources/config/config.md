# CloudAEye settings

<!-- A setting inside comment marks is not read. To change one, remove the marks around its
     line, or run /cloudaeye:config. The comment after a setting lists its options.
     This file covers its own directory and everything below it. A .cloudaeye.config further
     down wins over it, setting by setting. When a change touches files under different
     settings, it gets whichever asks for more review.
     A setting placed here overrides the same setting in CloudAEye's console settings. A
     setting left out follows the console, and CloudAEye's default where the console has none.
     Only CloudAEye's commands in your coding agent read this file: the reviews the GitHub App
     runs on its own follow the console settings.
     On a pull request, CloudAEye reads it from the target branch, so a pull request cannot
     change its own settings. -->


## Ultrareview

### Checks
<!-- A check set to false is not run. With Bugs, Security, AI slop score or Risk score false,
     nothing is approved automatically. -->
<!-- - PR checklist: true -->             <!-- true | false. The PR hygiene checklist. Pull requests only -->
<!-- - Bugs: true -->                     <!-- true | false. Bugs in the change -->
<!-- - Security: true -->                 <!-- true | false. Security issues, including leaked secrets -->
<!-- - AI slop score: true -->            <!-- true | false. How much careful manual review the change needs -->
<!-- - Risk score: true -->               <!-- true | false. Whether the change needs human review, and why -->
<!-- - Architecture: true -->             <!-- true | false. Architectural impact and layer boundaries -->
<!-- - Control flow: true -->             <!-- true | false. How the change alters execution order -->
<!-- - Task check: true -->               <!-- true | false. The change against its task. Runs when a task is given -->

### Limits
<!-- Hard limits: a change above any of these is never approved automatically. Left out, the
     console's limit applies, and CloudAEye's own check where the console sets none. -->
<!-- - Risk score: 40/100 -->             <!-- 0-100. The highest risk score approved automatically -->
<!-- - AI slop score: 50/100 -->          <!-- 0-100. The highest AI slop score approved automatically -->
<!-- - Review severity: medium -->        <!-- medium | low. The most severe finding approved automatically -->

### Human review policy
<!-- Pull requests only.
     Auto-assign human reviewer: when a change is not approved automatically, CloudAEye assigns
     human reviewers and requests their review on the pull request. With false it assigns
     nobody, and a human must still look.
     Max human reviewers to assign: one reviewer is assigned unless the instructions ask for
     more, up to this number.
     Instructions: plain words, as long as you like, carried on indented lines under the label.
     They can ask for more review, never less. -->
<!-- - Auto-assign human reviewer: true -->       <!-- true | false. Default true -->
<!-- - Max human reviewers to assign: 1 -->       <!-- 1 | 2 | 3. Default 1 -->
<!-- - Instructions: Changes under `services/payments/` always need two humans. Always ask for
       one human, even when CloudAEye approves. -->

### Risk-tier approval
<!-- Every change gets a risk tier from what it touches. With this on, an Elevated or Critical
     change always gets a human review. The reviewers are still the ones the human review policy
     assigns; on a pull request the report also recommends who else should look, and why:

     | Tier             | Typical changes                               | Approval path                      |
     |------------------|-----------------------------------------------|------------------------------------|
     | Tier 0: Low      | docs, comments, test-only changes, copy,      | approved automatically when the    |
     |                  | formatting                                    | checks pass                        |
     | Tier 1: Standard | feature code in non-critical services,        | approved automatically on a low    |
     |                  | internal tools                                | risk score; otherwise human review |
     | Tier 2: Elevated | shared libraries, public APIs, data models,   | human review required; code owner  |
     |                  | cross-service changes                         | recommended                        |
     | Tier 3: Critical | authentication, authorization, payments,      | human review required; an expert   |
     |                  | cryptography, data migrations, production     | and a Security reviewer            |
     |                  | infrastructure                                | recommended                        |

     code owner: the changed files' owner (CODEOWNERS, then .OWNERS.md). expert: someone
     CloudAEye confirms knows that code, from .OWNERS.md and the history. Security reviewer: a
     member of the .OWNERS.md team Security. Only people in your organisation are recommended. -->
<!-- - Risk tiers: false -->              <!-- true | false. Default false -->


## Findings shown
<!-- Which findings /cloudaeye:inspect, /cloudaeye:security and /cloudaeye:review show: one setting
     for all three, as the console's Posted comments setting (Settings > Code Review > Posted
     comments). Every finding carries a review category, a severity (how serious it is among
     findings of its kind) and a fix priority (how soon CloudAEye recommends fixing it). A setting
     left out follows the console, whose default shows Urgent and Important findings of Medium
     severity and above, in every review category. A finding these settings hide is not shown, and
     the review says in one line that these settings chose which findings to show. Ultrareview's verdict, the AI slop score and change risk read every finding. -->
<!-- - Fix priority: Urgent, Important --> <!-- Urgent | Important | Recommended | Optional, any of them. Urgent is always shown -->
<!-- - Minimum severity: medium -->       <!-- critical | high | medium | low | info -->
<!-- - Review categories: all -->         <!-- all, or the categories to show, comma-separated: a report (Bugs, Security, LLM security, AI agent security, MCP), a category by name, like Logic Errors, or by key, like logic_error -->
<!-- - Match: all -->                     <!-- all: a finding passes the fix priority, severity and category tests. any: it passes one -->


## Review
<!-- /cloudaeye:inspect, /cloudaeye:security, /cloudaeye:review -->

### LLM
<!-- Which models review the code, for the review commands and ultrareview's review; the other
     commands use the models set in the console settings. Read from the repository's top-level
     file only. Left out, each setting follows the console settings. A --model, --model-provider
     or --invert-model option on a command wins for that run.
     API key: with your own LLM and Provider openai, anthropic or deepseek. Write the name of an
     environment variable that holds the key, like $OPENAI_API_KEY, so the key stays out of the
     repository; a key written here can be read by anyone who can read the repository. Left out,
     the key saved in the console settings is used (Settings > LLM > Bring your own LLM). -->
<!-- - LLM: CloudAEye -->                 <!-- CloudAEye | your own -->
<!-- - Provider: openai -->               <!-- your own only: openai | anthropic | azure | aws_bedrock | gcp_vertex | groq | deepseek -->
<!-- - Model: gpt-6.1-terra -->           <!-- CloudAEye: a model the console offers. Your own: the provider's exact model name -->
<!-- - Model inversion: true -->          <!-- true | false. When AI authorship is detected, a different model family reviews the code. A Model or Provider set here wins over it -->
<!-- - API key: $OPENAI_API_KEY -->       <!-- your own only: an environment variable that holds the key, or the key -->

### Paths never reviewed
<!-- Before a commit only. One path or pattern per line, relative to this file's directory. -->
<!-- - Skip: `**/generated/**` -->

### Learning from feedback
<!-- CloudAEye learns from your team's thumbs up and down on its review comments, and from which
     comments were addressed before a pull request merged. It looks harder for the kinds of
     findings your team acts on and reports fewer of the kinds it ignores. Only your
     organisation's feedback is read. Read from the repository's top-level file only. Left out,
     each setting follows the console settings, where learning is off until turned on. -->
<!-- - Learn from feedback: false -->     <!-- true | false. Default false -->
<!-- - Duration: 90 -->                   <!-- 7-365. How many days of feedback CloudAEye reads. Default 90 -->


## Control flow
<!-- /cloudaeye:control-flow. Ultrareview uses these too. -->
<!-- - Effort: medium -->                 <!-- low | medium | high. Default medium. How far the map follows calls -->
<!-- - Across repositories: true -->      <!-- true | false. Default true -->


## Triage PRs
<!-- /cloudaeye:triage-prs. Read from the repository's top-level file only. -->
<!-- - OKRs: `docs/okrs-q4.md` -->        <!-- your team's key results in plain words, or a file that holds them -->
