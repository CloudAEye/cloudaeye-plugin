"""The settings files: what applies to a change, and what never does.

Run with `python -m pytest tests` from the plugin's root; needs git.

What would go wrong silently: settings read from nowhere turning into values (a review that
looks configured and is not); a directory's settings reaching a sibling directory or the
whole repository; a nested "paths never reviewed" pattern that git quietly ignores; a pull
request loosening its own limits; and a sync that drops a rule the team wrote.
"""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "cloudaeye_config.py"
_spec = importlib.util.spec_from_file_location("cloudaeye_config", SCRIPT)
CFG = sys.modules["cloudaeye_config"] = importlib.util.module_from_spec(_spec)   # dataclasses look it up
_spec.loader.exec_module(CFG)


def ce(root, *args, stdin=None):
    got = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *args],
                         input=stdin, capture_output=True, text=True, encoding="utf-8")
    return got


def ce_json(root, *args, stdin=None):
    got = ce(root, *args, stdin=stdin)
    return json.loads(got.stdout)


def git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def write(root, path, text="x\n"):
    p = Path(root) / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    for f in ("src/a.py", "docs/guide/b.md", "services/payments/api/c.py", "services/search/d.py"):
        write(root, f)
    return root


CHANGE_SETTINGS = ("ultrareview", "review", "control_flow", "triage")


# ── no files anywhere: CloudAEye's defaults and no rules ─────────────────────

def test_with_no_settings_file_anywhere_nothing_is_set_and_there_are_no_rules(repo):
    for changed in ([], ["src/a.py"], ["docs/guide/b.md", "services/payments/api/c.py"]):
        out = ce_json(repo, "effective", "--", *changed)
        assert not any(k in out for k in CHANGE_SETTINGS), out
        assert out["rules"] == [] and out["files"] == [] and out["applied"] == [] and out["problems"] == []
    assert ce(repo, "skip").stdout == ""


def test_the_template_with_every_setting_commented_out_is_still_the_defaults(repo):
    template = (SCRIPT.parent.parent / "resources" / "config")
    write(repo, ".cloudaeye.config", (template / "config.md").read_text(encoding="utf-8"))
    write(repo, ".cloudaeye.rules", (template / "rules.md").read_text(encoding="utf-8"))
    out = ce_json(repo, "effective", "--", "src/a.py")
    assert not any(k in out for k in CHANGE_SETTINGS), out
    assert out["rules"] == [] and out["problems"] == []


def test_with_no_files_on_the_target_branch_a_pull_request_gets_the_defaults(repo, tmp_path):
    origin = tmp_path / "origin.git"
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "init")
    git(tmp_path, "init", "-q", "--bare", str(origin))
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "push", "-q", "origin", "main")
    out = ce_json(repo, "effective", "--ref", "origin/main", "--", "src/a.py")
    assert not any(k in out for k in CHANGE_SETTINGS) and out["rules"] == []


# ── a file covers its own directory and everything below, nothing else ───────

def test_a_directory_file_applies_to_its_directory_and_below_and_never_to_a_sibling(repo):
    assert ce_json(repo, "set", "--dir", "services/payments", "ultrareview.limits.risk=20",
                   "ultrareview.max_reviewers=2")["file"] == "services/payments/.cloudaeye.config"

    deep = ce_json(repo, "effective", "--", "services/payments/api/c.py")
    assert deep["ultrareview"] == {"limits": {"risk": 20}, "max_reviewers": 2}
    assert deep["applied"] == ["services/payments/.cloudaeye.config"]

    for elsewhere in ("services/search/d.py", "src/a.py", "README.md"):
        out = ce_json(repo, "effective", "--", elsewhere)
        assert "ultrareview" not in out and out["applied"] == [], elsewhere


def test_the_nearest_file_wins_setting_by_setting_and_instructions_add_up(repo):
    ce(repo, "set", "ultrareview.limits.risk=40", "ultrareview.limits.slop=50")
    ce(repo, "add", "ultrareview.instructions", "Always one human for migrations.")
    ce(repo, "set", "--dir", "services/payments", "ultrareview.limits.risk=20")
    ce(repo, "add", "--dir", "services/payments", "ultrareview.instructions", "Payments need two humans.")

    out = ce_json(repo, "effective", "--", "services/payments/api/c.py")
    assert out["ultrareview"]["limits"] == {"risk": 20, "slop": 50}      # risk from below, slop from the root
    assert out["ultrareview"]["instructions"] == ["Always one human for migrations.", "Payments need two humans."]
    assert ce_json(repo, "effective", "--", "src/a.py")["ultrareview"] == {
        "limits": {"risk": 40, "slop": 50}, "instructions": ["Always one human for migrations."]}


def test_across_a_change_the_value_that_asks_for_more_review_wins(repo):
    ce(repo, "set", "ultrareview.limits.risk=40", "ultrareview.max_reviewers=1", "control_flow.effort=low")
    ce(repo, "set", "--dir", "docs", "ultrareview.limits.risk=80", "ultrareview.checks.architecture=off")
    ce(repo, "set", "--dir", "services/payments", "ultrareview.max_reviewers=3", "ultrareview.limits.severity=low",
       "control_flow.effort=high")

    docs_only = ce_json(repo, "effective", "--", "docs/guide/b.md")
    assert docs_only["ultrareview"]["limits"]["risk"] == 80
    assert docs_only["ultrareview"]["checks"] == {"architecture": False}

    both = ce_json(repo, "effective", "--", "docs/guide/b.md", "services/payments/api/c.py")
    assert both["ultrareview"]["limits"] == {"risk": 40, "severity": "low"}
    assert both["ultrareview"]["max_reviewers"] == 3
    assert both["control_flow"]["effort"] == "high"
    assert "checks" not in both["ultrareview"], "a check stays on unless every changed file's settings turn it off"


def test_assigning_human_review_is_off_only_when_every_changed_files_settings_say_so(repo):
    ce(repo, "set", "--dir", "docs", "ultrareview.assign_reviewers=false")
    assert "- Auto-assign human reviewer: false" in (repo / "docs" / ".cloudaeye.config").read_text(encoding="utf-8")
    assert ce_json(repo, "effective", "--", "docs/guide/b.md")["ultrareview"] == {"assign_reviewers": False}
    both = ce_json(repo, "effective", "--", "docs/guide/b.md", "src/a.py")
    assert "ultrareview" not in both, "true is the default; one file still wanting a reviewer keeps it"
    assert "error" in ce_json(repo, "set", "ultrareview.assign_reviewers=maybe")


def test_triage_reads_the_top_level_file_only(repo):
    assert "error" in ce_json(repo, "set", "--dir", "docs", "triage.okrs=`docs/okrs.md`")
    ce(repo, "set", "triage.okrs=`docs/okrs.md`")
    assert ce_json(repo, "effective", "--", "docs/guide/b.md")["triage"] == {"okrs": "`docs/okrs.md`"}


def _line(repo, start, d=""):
    text = (repo / d / ".cloudaeye.config").read_text(encoding="utf-8")
    return next(ln for ln in text.splitlines() if ln.startswith(start))


def test_the_options_beside_a_setting_survive_setting_it_and_commenting_it_out_and_stay_lined_up(repo):
    ce(repo, "set", "ultrareview.checks.security=off")
    column = _line(repo, "<!-- - Bugs:").index("<!-- true")
    line = _line(repo, "- Security:")
    assert line.startswith("- Security: false ") and line.endswith("<!-- true | false. Security issues, including leaked secrets -->")
    assert line.index("<!-- true") == column, "the options stay in their column"
    ce(repo, "set", "ultrareview.checks.security=-")
    line = _line(repo, "<!-- - Security:")
    assert line.startswith("<!-- - Security: false -->") and line.index("<!-- true") == column
    assert "ultrareview" not in ce_json(repo, "effective"), "commented out again: the default"


def test_a_yes_or_no_setting_is_written_true_or_false_and_older_words_still_read(repo):
    ce(repo, "set", "ultrareview.checks.bugs=off", "control_flow.cross_repo=no", "ultrareview.assign_reviewers=False")
    assert _line(repo, "- Bugs:").startswith("- Bugs: false")
    assert _line(repo, "- Across repositories:").startswith("- Across repositories: false")
    assert _line(repo, "- Auto-assign human reviewer:").startswith("- Auto-assign human reviewer: false")
    out = ce_json(repo, "effective")
    assert out["ultrareview"]["checks"] == {"bugs": False} and out["control_flow"] == {"cross_repo": False}
    write(repo, ".cloudaeye.config", "## Control flow\n- Across repositories: yes\n## Ultrareview\n### Checks\n"
                                     "- Bugs: on\n- Security: TRUE\n")
    out = ce_json(repo, "effective")
    assert out["control_flow"] == {"cross_repo": True} and out["ultrareview"]["checks"] == {"bugs": True,
                                                                                            "security": True}
    assert out["problems"] == []
    assert "true or false" in ce_json(repo, "set", "ultrareview.checks.bugs=maybe")["error"]


PARAGRAPH = ("Changes under `services/payments/` always need two humans. Pull requests from the Platform team "
             "need one reviewer from outside the team, e.g. from Security.")


def test_the_instructions_are_one_paragraph_carried_on_indented_lines(repo):
    write(repo, ".cloudaeye.config",
          "## Ultrareview\n### Human review policy\n- Max human reviewers to assign: 2\n"
          "- Instructions: Changes under `services/payments/` always need two humans. Pull requests\n"
          "  from the Platform team need one reviewer from outside the team, e.g. from Security.\n"
          "  <!-- plain words -->\n"
          "- Auto-assign human reviewer: true\n")
    out = ce_json(repo, "effective")
    assert out["ultrareview"]["instructions"] == [PARAGRAPH], "read whole, never split on its dots"
    assert out["ultrareview"]["max_reviewers"] == 2 and out["ultrareview"]["assign_reviewers"] is True
    assert out["problems"] == []


def test_set_add_and_clear_rewrite_the_paragraph_in_place(repo):
    ce(repo, "set", f"ultrareview.instructions={PARAGRAPH}")
    lines = (repo / ".cloudaeye.config").read_text(encoding="utf-8").splitlines()
    start = lines.index(next(ln for ln in lines if ln.startswith("- Instructions:")))
    assert lines[start + 1].startswith("  ") and all(len(ln) <= 96 for ln in lines[start:start + 3]), \
        "wrapped onto indented lines, to be read"
    assert ce_json(repo, "effective")["ultrareview"]["instructions"] == [PARAGRAPH]
    ce(repo, "add", "ultrareview.instructions", "Always one human for migrations.")
    assert ce_json(repo, "effective")["ultrareview"]["instructions"] == [PARAGRAPH + " Always one human for migrations."]
    ce(repo, "set", "ultrareview.instructions=Two humans for payments.")
    assert ce_json(repo, "effective")["ultrareview"]["instructions"] == ["Two humans for payments."]
    text = (repo / ".cloudaeye.config").read_text(encoding="utf-8")
    assert blank(text).count("- Instructions:") == 1 and "Platform" not in blank(text), "replaced, never kept twice"
    ce(repo, "clear", "ultrareview.instructions")
    assert "ultrareview" not in ce_json(repo, "effective")
    assert "comment marks" in ce_json(repo, "set", "ultrareview.instructions=a --> b")["error"]
    assert "at most 2000" in ce_json(repo, "set", "ultrareview.instructions=" + "x " * 1100)["error"]


def blank(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def test_the_llm_is_read_from_the_top_level_file_only(repo):
    out = ce_json(repo, "set", "review.llm=Your Own", "review.provider=OpenAI", "review.model=`gpt-6.1-terra`",
                  "review.invert_model=false")
    assert out["values"]["review"] == {"llm": "your own", "provider": "openai", "model": "gpt-6.1-terra",
                                       "invert_model": False}
    assert ce_json(repo, "effective", "--", "docs/guide/b.md")["review"] == out["values"]["review"]
    assert "top-level" in ce_json(repo, "set", "--dir", "docs", "review.model=other")["error"]
    write(repo, "docs/.cloudaeye.config", "## Review\n### LLM\n- Model: other\n")
    got = ce_json(repo, "effective", "--", "docs/guide/b.md")
    assert got["review"]["model"] == "gpt-6.1-terra"
    assert any("Model is read from the repository's top-level" in p for p in got["problems"])
    assert "not one name" in ce_json(repo, "set", "review.model=two words")["error"]
    assert "not one of" in ce_json(repo, "set", "review.provider=somewhere")["error"]


def test_with_cloudaeyes_models_a_provider_is_left_out_and_said(repo):
    ce(repo, "set", "review.llm=cloudaeye", "review.provider=azure", "review.model=gpt-6.1-terra")
    out = ce_json(repo, "effective")
    assert out["review"] == {"llm": "CloudAEye", "model": "gpt-6.1-terra"}
    assert any("Provider is for your own LLM only" in p for p in out["problems"])


def test_the_template_lists_every_setting_commented_out_with_its_options_beside_it(repo):
    template = (ROOT / "resources" / "config" / "config.md").read_text(encoding="utf-8")
    for s in CFG.SETTINGS:
        if s.hidden:                     # read from an older file, never offered
            assert f"- {s.label}:" not in template, s.key
            continue
        if s.kind in ("list", "paragraph"):
            assert f"<!-- - {s.label}:" in template, s.key
            continue
        line = next((ln for ln in template.splitlines() if ln.startswith(f"<!-- - {s.label}:")
                     and CFG._find_line(template.split("\n"), s, *CFG._block(template.split("\n"), s))
                     == template.split("\n").index(ln)), None)
        assert line and re.search(r"-->\s+<!-- \S", line), f"{s.key}: commented out, its options beside it"
    assert "$OPENAI_API_KEY" in template and "can be read by anyone who can read the repository" in template
    assert ce_json(repo, "effective")["rules"] == [] and "review" not in ce_json(repo, "effective")


def test_a_directory_rule_covers_that_directory_and_below_only(repo):
    ce(repo, "add-rule", "--dir", "services/payments", "--heading", "Money", "--text", "Amounts are Decimal.")
    ce(repo, "add-rule", "--dir", "services/payments", "--heading", "Auth", "--text", "Routes check auth.",
       "--paths", "api/")
    ce(repo, "add-rule", "--heading", "Logs", "--text", "No request bodies in logs.")
    rules = ce_json(repo, "effective", "--", "src/a.py")["rules"]
    by_text = {r["text"]: r["paths"] for r in rules}
    assert by_text == {
        "No request bodies in logs.": [],                          # the root file: every file
        "Amounts are Decimal.": ["services/payments/"],            # its directory and below
        "Routes check auth.": ["services/payments/api/"],          # "Applies to" is relative to it
    }
    assert "error" in ce_json(repo, "add-rule", "--dir", "docs", "--heading", "x", "--text", "y",
                              "--paths", "../src")


def test_a_nested_skip_pattern_leaves_out_its_directory_and_below_as_git_reads_it(repo):
    for f in ("services/payments/fixtures/f.json", "services/payments/api/fixtures/g.json",
              "services/search/fixtures/h.json", "generated/top.py", "src/generated/deep.py"):
        write(repo, f)
    ce(repo, "add", "--dir", "services/payments", "review.skip", "**/fixtures/")
    ce(repo, "add", "review.skip", "**/generated/**")
    git(repo, "add", "--intent-to-add", ".")

    specs = [s for s in ce(repo, "skip").stdout.splitlines() if s]
    left = subprocess.run(["git", "-C", str(repo), "diff", "--name-only", "--", ".",
                           *[f":(exclude){s}" for s in specs]],
                          capture_output=True, text=True, check=True).stdout.split()
    assert "services/payments/fixtures/f.json" not in left       # the directory itself
    assert "services/payments/api/fixtures/g.json" not in left   # and below
    assert "services/search/fixtures/h.json" in left             # never a sibling
    assert "generated/top.py" not in left and "src/generated/deep.py" not in left
    assert "src/a.py" in left


# ── a pull request reads the target branch ───────────────────────────────────

def test_a_pull_request_cannot_loosen_its_own_settings(repo, tmp_path):
    origin = tmp_path / "origin.git"
    ce(repo, "set", "ultrareview.limits.risk=40")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "init")
    git(tmp_path, "init", "-q", "--bare", str(origin))
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "-b", "feature")
    ce(repo, "set", "ultrareview.limits.risk=95")
    git(repo, "commit", "-qam", "loosen")

    pr = ce_json(repo, "effective", "--ref", "origin/main", "--", ".cloudaeye.config", "src/a.py")
    assert pr["ultrareview"]["limits"]["risk"] == 40
    assert pr["pending"] == [".cloudaeye.config"]
    assert ce_json(repo, "effective", "--", "src/a.py")["ultrareview"]["limits"]["risk"] == 95


# ── the sync ─────────────────────────────────────────────────────────────────

CONSOLE = {"status": "ok", "repo_full": "acme/svc", "source": "account", "settings": {
    "ultrareview.checks.security": False, "ultrareview.limits.risk": 40, "ultrareview.limits.severity": "medium",
    "ultrareview.assign_reviewers": False, "ultrareview.max_reviewers": 2,
    "ultrareview.instructions": "Changes under `services/payments/` always need two humans."}}


def test_seeding_writes_only_what_the_console_sets_and_reads_back_the_same(repo):
    out = ce_json(repo, "seed", "--file", "-", stdin=json.dumps(CONSOLE))
    assert out["written"] is True and out["source"] == "account" and out["problems"] == []
    assert sorted(out["set"]) == sorted(CONSOLE["settings"])
    got = ce_json(repo, "effective", "--", "src/a.py")["ultrareview"]
    assert got == {"checks": {"security": False}, "limits": {"risk": 40, "severity": "medium"},
                   "assign_reviewers": False, "max_reviewers": 2,
                   "instructions": ["Changes under `services/payments/` always need two humans."]}
    text = (repo / ".cloudaeye.config").read_text(encoding="utf-8")
    assert "<!-- - Bugs: true -->" in text, "what the console leaves at its default stays commented out"


def test_a_console_at_its_defaults_or_unreadable_writes_no_file(repo):
    out = ce_json(repo, "seed", "--file", "-", stdin=json.dumps({**CONSOLE, "settings": {}}))
    assert out["written"] is False and not (repo / ".cloudaeye.config").exists()
    out = ce_json(repo, "seed", "--file", "-", stdin=json.dumps(
        {"status": "ok", "source": "none", "settings": {}, "error": "review service returned 404"}))
    assert out["written"] is False and out["problems"] == ["review service returned 404"]
    assert "not the ultrareview_settings tool's JSON" in ce_json(repo, "seed", "--file", "-", stdin="nope")["error"]
    out = ce_json(repo, "seed", "--file", "-", stdin=json.dumps(
        {**CONSOLE, "settings": {"ultrareview.limits.risk": 140, "review.model": "x"}}))
    assert out["set"] == [] and len(out["problems"]) == 2, "a bad value or a key it does not hold costs its line"
    assert out["written"] is False and not (repo / ".cloudaeye.config").exists()


def test_the_sync_creates_no_file_when_there_is_nothing_to_sync(repo):
    out = ce_json(repo, "sync-rules", "--file", "-", stdin=json.dumps({"status": "ok", "rules": []}))
    assert out["written"] is False and not (repo / ".cloudaeye.rules").exists()


def test_the_sync_replaces_its_own_rules_and_keeps_the_teams(repo):
    ce(repo, "add-rule", "--heading", "Ours", "--text", "Our own rule.")
    first = {"status": "ok", "rules": [{"id": "r2", "text": "Say why.", "paths": []},
                                       {"id": "r7", "text": "ORM only.", "paths": ["src/db/"]}]}
    assert ce_json(repo, "sync-rules", "--file", "-", stdin=json.dumps(first))["added"] == ["r2", "r7"]
    second = {"status": "ok", "rules": [{"id": "r7", "text": "ORM only, no raw SQL.", "paths": ["src/db/"]}]}
    out = ce_json(repo, "sync-rules", "--file", "-", stdin=json.dumps(second))
    assert out["removed"] == ["r2"] and out["yours"] == 1
    texts = {r["text"] for r in ce_json(repo, "effective")["rules"]}
    assert texts == {"ORM only, no raw SQL.", "Our own rule."}
    # an organisation that removed every rule: the synced ones go, the team's stay
    ce(repo, "sync-rules", "--file", "-", stdin=json.dumps({"status": "ok", "rules": []}))
    assert {r["text"] for r in ce_json(repo, "effective")["rules"]} == {"Our own rule."}


# ── files people edit by hand ────────────────────────────────────────────────

def test_a_byte_order_mark_and_windows_line_endings_read_like_any_file(repo, tmp_path):
    """Notepad saves UTF-8 with a byte-order mark, which hid the first heading and with it the file."""
    (repo / ".cloudaeye.config").write_bytes(
        b"\xef\xbb\xbf## Ultrareview\r\n\r\n### Limits\r\n- Risk score: 40 / 100\r\n\r\n"
        b"### Checks\r\n- Security: OFF <!-- true | false -->\r\n")
    (repo / "docs" / ".cloudaeye.rules").write_bytes(b"\xef\xbb\xbf## r5\r\nSynced rule.\r\n")
    for ref in ("", "base"):
        if ref:
            git(repo, "add", "-A")
            git(repo, "-c", "core.autocrlf=false", "commit", "-qm", "crlf")
            git(repo, "branch", "-q", "base")
        out = ce_json(repo, "effective", *(["--ref", ref] if ref else []))
        assert out["ultrareview"] == {"limits": {"risk": 40}, "checks": {"security": False}}, ref
        assert out["rules"] == [{"id": "r5", "text": "Synced rule.", "paths": ["docs/"]}], ref
        assert out["problems"] == [], ref


def test_a_setting_written_twice_is_said_and_the_last_one_used(repo):
    write(repo, ".cloudaeye.config", "## Ultrareview\n### Limits\n- Risk score: 40\n- Risk score: 30\n")
    out = ce_json(repo, "effective")
    assert out["ultrareview"]["limits"]["risk"] == 30
    assert out["problems"] == [".cloudaeye.config line 4: Risk score is also set on line 3; line 4 is used"]


def test_a_mistake_costs_its_line_and_is_named(repo):
    write(repo, ".cloudaeye.config", "## Ultrareview\n### Limits\n- Risk scroe: 10\n- Review severity: high\n"
                                     "- AI slop score: 50\n## Somewhere\n- Foo: bar\n")
    out = ce_json(repo, "effective")
    assert out["ultrareview"] == {"limits": {"slop": 50}}
    assert len(out["problems"]) == 3
    assert "error" in ce_json(repo, "set", "ultrareview.limits.risk=140")
    assert "error" in ce_json(repo, "add", "review.skip", "../outside")


def test_show_in_a_directory_says_what_it_inherits_and_leaves_triage_to_the_root(repo):
    ce(repo, "set", "ultrareview.limits.risk=40", "triage.okrs=x")
    ce(repo, "set", "--dir", "docs", "ultrareview.limits.slop=30")
    out = ce_json(repo, "show", "--dir", "./docs/")
    assert out["file"] == "docs/.cloudaeye.config" and out["exists"] and out["elsewhere"] == [".cloudaeye.config"]
    rows = {r["key"]: r for r in out["settings"]}
    assert rows["ultrareview.limits.risk"]["value"] is None and rows["ultrareview.limits.risk"]["inherited"] == 40
    assert rows["ultrareview.limits.risk"]["inherited_from"] == "the root"
    assert rows["ultrareview.limits.slop"]["value"] == 30
    assert not any(k.startswith("triage.") for k in rows)
    assert "error" in ce_json(repo, "show", "--dir", "nowhere")


def test_clearing_a_list_and_a_sync_that_is_not_the_tools_answer(repo):
    ce(repo, "add", "review.skip", "vendor/")
    ce(repo, "add", "ultrareview.instructions", "Two humans for payments.")
    assert "review" not in ce_json(repo, "clear", "review.skip")["values"]
    assert ce_json(repo, "effective")["ultrareview"]["instructions"] == ["Two humans for payments."]
    assert "not the review_rules tool's JSON" in ce_json(repo, "sync-rules", "--file", "-", stdin="not json")["error"]
    assert "setup_required" in ce_json(repo, "sync-rules", "--file", "-",
                                       stdin=json.dumps({"status": "error", "error": "setup_required"}))["error"]


# ── what people read ─────────────────────────────────────────────────────────

def test_a_directory_file_offers_no_triage_section_and_the_template_claims_nothing_false(repo):
    ce(repo, "set", "--dir", "docs", "ultrareview.max_reviewers=3")
    text = (repo / "docs" / ".cloudaeye.config").read_text(encoding="utf-8")
    assert text.startswith("# CloudAEye settings: docs/")
    assert "Triage" not in text, "triage reads the root file only"
    assert "### LLM" not in text and "### Paths never reviewed" in text, "so does the LLM"
    ce(repo, "set", "ultrareview.max_reviewers=2")
    root_text = (repo / ".cloudaeye.config").read_text(encoding="utf-8")
    assert "## Triage PRs" in root_text and "### LLM" in root_text
    assert "Every command posts" not in root_text, "the reviews and describe post nothing"


def test_show_says_what_a_setting_is_when_no_file_names_it_and_never_a_limit_number(repo):
    rows = {r["key"]: r for r in ce_json(repo, "show")["settings"]}
    assert rows["ultrareview.checks.bugs"]["default"] == rows["ultrareview.checks.security"]["default"] == "true"
    assert rows["ultrareview.checks.bugs"]["options"] == ["true", "false"]
    assert rows["ultrareview.assign_reviewers"]["default"] == "true"
    assert rows["control_flow.effort"]["default"] == "medium"
    assert rows["control_flow.cross_repo"]["options"] == ["true", "false"]
    assert rows["ultrareview.instructions"]["default"] == "none"
    assert rows["review.llm"]["options"] == ["CloudAEye", "your own"]
    assert rows["review.model"]["default"] == "the console setting"
    for limit in ("ultrareview.limits.risk", "ultrareview.limits.slop", "ultrareview.limits.severity"):
        assert rows[limit]["default"] == "CloudAEye's own check", "how that check is built is never printed"


def test_a_mistyped_setting_name_suggests_the_real_one(repo):
    write(repo, ".cloudaeye.config", "## Ultrareview\n### Limits\n- Risk: 40\n### Human review policy\n"
                                     "- Max reviewers: 2\n")
    problems = ce_json(repo, "effective")["problems"]
    assert problems[0].endswith("did you mean 'Risk score'?")
    assert problems[1].endswith("did you mean 'Max human reviewers to assign'?")


# ── the repository's own LLM key ─────────────────────────────────────────────

KEY = "sk-test-0123456789abcdefTOPSECRET"
TOKEN = "ab" * 32


def _own_llm(repo, key=KEY, provider="openai"):
    out = ce(repo, "set", "review.llm=your own", f"review.provider={provider}", "review.model=gpt-6.1-terra",
             f"review.api_key={key}")
    return out


def test_an_api_key_is_never_printed_by_any_command(repo):
    outputs = [_own_llm(repo).stdout, ce(repo, "show").stdout, ce(repo, "effective", "--", "src/a.py").stdout]
    assert all(KEY not in out for out in outputs)
    assert json.loads(outputs[0])["values"]["review"]["api_key"] == "written in the file"
    row = next(r for r in json.loads(outputs[1])["settings"] if r["key"] == "review.api_key")
    assert row["value"] == "written in the file" and row["default"] == "the key saved in the console settings"
    assert json.loads(outputs[2])["review"]["api_key"] == {"from": "written in the file", "found": True}
    assert KEY in (repo / ".cloudaeye.config").read_text(encoding="utf-8"), "a team may write it in the file"


def test_a_key_that_is_mistyped_or_on_the_wrong_line_is_named_without_repeating_it(repo):
    bad = ce(repo, "set", "review.api_key=has a space")
    assert "has a space" not in bad.stdout and "not a key" in json.loads(bad.stdout)["error"]
    write(repo, ".cloudaeye.config", f"## Ultrareview\n### Limits\n- API key: {KEY}\n- {KEY}\n")
    out = ce(repo, "effective")
    assert KEY not in out.stdout and len(json.loads(out.stdout)["problems"]) == 2


def test_a_key_named_by_an_environment_variable_is_read_where_the_command_runs(repo, monkeypatch):
    monkeypatch.delenv("CE_TEST_LLM_KEY", raising=False)
    _own_llm(repo, key="$CE_TEST_LLM_KEY")
    missing = ce_json(repo, "effective")
    assert missing["review"]["api_key"] == {"from": "$CE_TEST_LLM_KEY", "found": False}
    assert any("$CE_TEST_LLM_KEY is not set here" in p for p in missing["problems"])
    monkeypatch.setenv("CE_TEST_LLM_KEY", KEY)
    _own_llm(repo, key="${CE_TEST_LLM_KEY}")
    found = ce(repo, "effective")
    assert KEY not in found.stdout
    assert json.loads(found.stdout)["review"]["api_key"] == {"from": "$CE_TEST_LLM_KEY", "found": True}


def test_the_key_is_used_only_with_your_own_llm_and_a_provider_whose_credential_is_one_key(repo):
    _own_llm(repo, provider="azure")
    azure = ce_json(repo, "effective")
    assert "api_key" not in azure["review"] and any("CloudAEye console settings" in p for p in azure["problems"])
    ce(repo, "set", "review.llm=CloudAEye", "review.provider=-")
    cloudaeye = ce_json(repo, "effective")
    assert "api_key" not in cloudaeye["review"] and any("for your own LLM" in p for p in cloudaeye["problems"])


@pytest.fixture
def key_route():
    """A stand-in for CloudAEye's key route on localhost: what it was sent, and what it answers."""
    import http.server
    import threading

    got = {"answer": 200, "requests": []}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            got["requests"].append({"path": self.path, "token": self.headers.get("X-Key-Token"),
                                    "body": json.loads(body)})
            self.send_response(got["answer"])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"stored": True} if got["answer"] == 200
                                        else {"error": "invalid key token"}).encode())

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    got["url"] = f"http://127.0.0.1:{server.server_port}/llm-key/s1"
    yield got
    server.shutdown()


def test_the_key_is_sent_to_the_sessions_key_address_and_never_printed(repo, key_route, monkeypatch):
    _own_llm(repo)
    monkeypatch.setenv("CE_KEY_TOKEN", TOKEN)
    out = ce(repo, "effective", "--send-key", key_route["url"], "--", "src/a.py")
    assert KEY not in out.stdout and TOKEN not in out.stdout
    assert json.loads(out.stdout)["review"]["api_key"] == {"from": "written in the file", "found": True, "sent": True}
    assert key_route["requests"] == [{"path": "/llm-key/s1", "token": TOKEN, "body": {"api_key": KEY}}]

    key_route["answer"] = 401
    refused = ce_json(repo, "effective", "--send-key", key_route["url"])
    assert refused["review"]["api_key"]["sent"] is False and "invalid key token" in refused["review"]["api_key"]["send_error"]
    assert any("saved in the console settings is used" in p for p in refused["problems"])


def test_the_key_goes_nowhere_but_https_or_this_machine(repo, key_route, monkeypatch):
    _own_llm(repo)
    monkeypatch.setenv("CE_KEY_TOKEN", TOKEN)
    out = ce_json(repo, "effective", "--send-key", "http://example.com/llm-key/s1")
    assert out["review"]["api_key"]["sent"] is False and "HTTPS" in out["review"]["api_key"]["send_error"]
    monkeypatch.setenv("CE_KEY_TOKEN", "not-a-token")
    assert ce_json(repo, "effective", "--send-key", key_route["url"])["review"]["api_key"]["sent"] is False
    assert key_route["requests"] == []


def test_a_file_written_before_the_findings_policy_keeps_its_floor_as_the_minimum_severity(repo):
    write(repo, ".cloudaeye.config", "## Review\n\n### Severity floor\n- Severity floor: all\n")
    out = ce_json(repo, "effective")
    assert out["findings"] == {"min_severity": "info"} and "review" not in out


def test_across_the_changes_files_more_findings_are_shown_never_fewer(repo):
    write(repo, ".cloudaeye.config", "## Findings shown\n- Fix priority: Urgent\n- Minimum severity: high\n")
    write(repo, "svc/.cloudaeye.config", "## Findings shown\n- Fix priority: Recommended\n- Minimum severity: low\n"
                                         "- Match: any\n")
    findings = ce_json(repo, "effective", "--", "svc/a.py", "b.py")["findings"]
    assert findings == {"fix_priority": ["urgent", "recommended"], "min_severity": "low", "match": "any"}


#: the console's documentation of the review categories (cloudaeye-docs, review-code.md, "Review Categories")
DOCS_CATEGORIES = {
    "bugs": "Logic Errors, Syntax / Compile Errors, Code Signature / Contract, Edge Case Handling, Input "
            "Validation, Error Handling, Concurrency Safety, Performance, Duplicate Code, Code Clarity, "
            "Naming Consistency, Dead Import",
    "security": "Injection Attacks, Authentication & Authorization, Sensitive Data Exposure, Insecure "
                "Deserialization, Security Misconfiguration, XML External Entity (XXE)",
    "llm security": "LLM01: Prompt Injection, LLM02: Insecure Output Handling, LLM03: Sensitive Data to External "
                    "LLM, LLM07: System Prompt Leakage, LLM08: Vector DB Tenant Isolation, LLM09: Misinformation "
                    "Risk, LLM10: Unbounded Consumption",
    "ai agent security": "ASI01: Goal Manipulation, ASI02: Memory Poisoning, ASI03: Tool Misuse & Chaining, "
                         "ASI04: Privilege Compromise in Delegation, ASI05: Runaway Agents, ASI06: Cascading "
                         "Hallucination, ASI07: Repudiation & Untraceability, ASI08: Approval Fatigue, ASI09: "
                         "Agent RCE, ASI10: Rogue Agent Injection",
    "mcp": "Server Metadata, Tool Definitions, Resource Definitions, Prompt Definitions, Parameter Descriptions, "
           "Optional vs Required Parameters, Complex Types, Hidden Parameters, Validation Constraints, Return "
           "Type Annotations, Content Formatting, Response Size, Async Correctness, Error Handling, Internal "
           "Detail Leakage, Graceful Degradation, Timeout Handling, Tool Safety Annotations, Tool Availability, "
           "Prompt Injection in ctx.sample, LLM Response Validation, Elicitation Patterns",
}


def categories(repo, line, *paths):
    write(repo, ".cloudaeye.config", f"## Findings shown\n- Review categories: {line}\n")
    return ce_json(repo, "effective", "--", *paths)


def test_the_template_has_the_one_review_categories_line_between_minimum_severity_and_match():
    template = (ROOT / "resources" / "config" / "config.md").read_text(encoding="utf-8")
    sections = [line for line in template.splitlines() if line.startswith("## ")]
    assert "## Findings shown" in sections and "### Findings shown" not in template, \
        "one section for every review command"
    lines = [ln for ln in template.splitlines() if ln.startswith("<!-- - ")]
    labels = [ln.split(":")[0].removeprefix("<!-- - ") for ln in lines]
    assert labels[labels.index("Minimum severity") + 1:][:2] == ["Review categories", "Match"]
    assert "### Review categories" not in template and "- Logic Errors:" not in template


def test_the_category_table_is_the_servers_and_the_docs_names_each_resolve_to_one_category():
    assert len(CFG.REVIEW_CATEGORIES) == 66 == len(set(CFG.REVIEW_CATEGORIES))
    assert {g: len(rows) for g, _, rows in CFG.REVIEW_REPORTS} == {
        "bugs": 20, "security": 7, "llm security": 7, "ai agent security": 10, "mcp": 22}
    assert not [n for n in CFG.CATEGORY_NAME.values() if "," in n], "a name with a comma could not be listed"
    reports = {g: {k for k, _ in rows} for g, _, rows in CFG.REVIEW_REPORTS}
    for report, names in DOCS_CATEGORIES.items():
        for name in names.split(", "):
            keys = CFG.categories_of(name)
            if name == "Error Handling" and report == "mcp":
                assert keys == ["error_handling"], "the bare name is the bug category's"
                continue
            assert len(keys) == 1 and keys[0] in reports[report], (report, name, keys)
    assert CFG.categories_of("MCP: Error Handling") == ["mcp_error_handling"]
    assert CFG.categories_of("LLM02: Insecure Output Handling [Non\u2011Agentic, Critical], Logic Errors") == [
        "logic_error", "improper_output_handling"]
    assert CFG.categories_of("MCP: Server Metadata") == CFG.categories_of("Server Metadata")


def test_a_review_categories_line_gives_the_findings_policy_the_keys_in_the_servers_order(repo):
    out = categories(repo, "Bugs, Injection Attacks")
    keys = out["findings"]["category"]
    assert keys == [k for k in CFG.REVIEW_CATEGORIES
                    if k in {r[0] for r in next(g for g in CFG.REVIEW_REPORTS if g[0] == "bugs")[2]}
                    | {"injection_protection"}]
    assert "logic_error" in keys and "injection_protection" in keys and "prompt_injection" not in keys
    assert categories(repo, "logic-error, LOGIC ERRORS, Logic_Errors, LLM01: Prompt Injection")["findings"][
        "category"] == ["logic_error", "prompt_injection"]
    assert categories(repo, "Bugs, all")["findings"]["category"] == ["all"]
    assert categories(repo, "all")["findings"]["category"] == ["all"]
    assert categories(repo, "Bugs, Security, LLM security, AI agent security, MCP")["findings"]["category"] == ["all"]


def test_an_unknown_review_category_is_named_with_a_close_match_and_the_default_stands(repo):
    out = categories(repo, "Logic Eror")
    assert "category" not in out.get("findings", {})
    assert any("'Logic Eror'" in p and "did you mean 'Logic Errors'" in p for p in out["problems"])
    typo_beside_all = categories(repo, "all, Injection Atacks")
    assert any("Injection Atacks" in p for p in typo_beside_all["problems"])
    assert "category" not in typo_beside_all.get("findings", {})


def test_across_the_changes_files_the_review_categories_are_the_union(repo):
    write(repo, ".cloudaeye.config", "## Findings shown\n- Review categories: Logic Errors\n")
    write(repo, "svc/.cloudaeye.config", "## Findings shown\n- Review categories: Injection Attacks, Logic Errors\n")
    assert ce_json(repo, "effective", "--", "svc/a.py", "b.py")["findings"]["category"] == [
        "logic_error", "injection_protection"]
    assert ce_json(repo, "effective", "--", "b.py")["findings"]["category"] == ["logic_error"]
    write(repo, "svc/.cloudaeye.config", "## Findings shown\n- Review categories: all\n")
    assert ce_json(repo, "effective", "--", "svc/a.py", "b.py")["findings"]["category"] == ["all"]


def test_set_writes_the_words_given_and_show_prints_them_as_names(repo):
    ce(repo, "set", "findings.category=bugs,  Injection Attacks")
    text = (repo / ".cloudaeye.config").read_text(encoding="utf-8")
    assert "\n- Review categories: bugs, Injection Attacks" in text
    row = {r["key"]: r for r in ce_json(repo, "show")["settings"]}["findings.category"]
    assert row["value"].startswith("Duplicate Code, ") and row["value"].endswith("Injection Attacks")
    assert "error" in ce_json(repo, "set", "findings.category=Nonsense")


def test_show_prints_a_list_of_choices_as_the_file_writes_it(repo):
    write(repo, ".cloudaeye.config", "## Findings shown\n- Fix priority: important, RECOMMENDED\n")
    rows = {r["key"]: r for r in ce_json(repo, "show")["settings"]}
    assert rows["findings.fix_priority"]["value"] == "Important, Recommended"


def test_setting_one_in_a_file_from_before_the_section_adds_the_section(repo):
    write(repo, ".cloudaeye.config", "## Ultrareview\n\n### Checks\n- Bugs: true\n\n\n## Review\n\n"
                                     "### Paths never reviewed\n- Skip: `gen/`\n")
    ce(repo, "set", "findings.min_severity=high", "findings.match=any")
    text = (repo / ".cloudaeye.config").read_text(encoding="utf-8")
    assert text.index("## Ultrareview") < text.index("## Findings shown") < text.index("## Review")
    assert "\n- Minimum severity: high" in text and "\n- Match: any" in text
    assert ce_json(repo, "effective")["findings"] == {"match": "any", "min_severity": "high"}


def test_setting_the_minimum_retires_the_old_floor_and_the_old_key_points_to_the_new_one(repo):
    write(repo, ".cloudaeye.config", "## Review\n\n### Severity floor\n- Severity floor: high\n")
    ce(repo, "set", "findings.min_severity=low")
    text = (repo / ".cloudaeye.config").read_text(encoding="utf-8")
    assert "<!-- - Severity floor: high -->" in text and "\n- Minimum severity: low" in text
    assert "Minimum severity" in ce_json(repo, "set", "review.severity_floor=high")["error"]
    assert "review.severity_floor" not in {r["key"] for r in ce_json(repo, "show")["settings"]}


def test_learning_from_feedback_is_read_from_the_top_level_file_only(repo):
    write(repo, ".cloudaeye.config", "## Review\n\n### Learning from feedback\n- Learn from feedback: true\n"
                                     "- Duration: 30\n")
    write(repo, "svc/.cloudaeye.config", "## Review\n\n### Learning from feedback\n- Duration: 200\n")
    out = ce_json(repo, "effective", "--", "svc/a.py")
    assert out["review"]["learning"] == {"enabled": True, "duration_days": 30}
    assert any("top-level" in p and "Duration" in p for p in out["problems"])
    assert "| 7-365" not in json.dumps(ce_json(repo, "show", "--dir", "svc")["settings"]), \
        "a directory's file never offers what only the root file can set"
