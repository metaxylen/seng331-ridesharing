"""Tests for .githooks/commit-msg, run against a temporary git repo."""

import shutil
import subprocess
from pathlib import Path

import pytest

if shutil.which("git") is None:
    pytest.skip("git is not installed", allow_module_level=True)

HOOK_SRC = Path(__file__).resolve().parent.parent / ".githooks" / "commit-msg"

TABLE = """# Agent instructions

| Person | git user.name | git user.email | GitHub username |
|---|---|---|---|
| Alparslan | Alparslan | alpxylene@gmail.com | metaxylen |
| Doruk | Doruk | (pending, set in T0.4D) | DorukSanchezz |
| Yiğit Burak | Yiğit Burak | yigit@example.com | yigitbc |
"""


@pytest.fixture
def repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "AGENTS.md").write_text(TABLE, encoding="utf-8")
    hook_dir = tmp_path / ".githooks"
    hook_dir.mkdir()
    dst = hook_dir / "commit-msg"
    shutil.copy(HOOK_SRC, dst)
    dst.chmod(0o755)
    return tmp_path


def run_hook(repo, message, email="alpxylene@gmail.com", name="Alparslan"):
    msg = repo / "MSG"
    msg.write_text(message, encoding="utf-8")
    env = {
        "PATH": __import__("os").environ["PATH"],
        "HOME": str(repo),
        "GIT_AUTHOR_NAME": name,
        "GIT_AUTHOR_EMAIL": email,
        "GIT_CONFIG_NOSYSTEM": "1",
        "LC_ALL": "en_US.UTF-8",
    }
    return subprocess.run(
        [str(repo / ".githooks" / "commit-msg"), str(msg)],
        check=False, cwd=repo, env=env, capture_output=True, text=True,
    )


GOOD = (
    "feat(T2.1): draw trip times from a lognormal\n\n"
    "Converts mean/sd to mu, sigma.\n\n"
    "Task: T2.1\nBy: Alparslan\n"
)


def test_valid_feat_with_body(repo):
    assert run_hook(repo, GOOD).returncode == 0


def test_comment_lines_ignored(repo):
    assert run_hook(repo, GOOD + "# Please enter the commit message\n").returncode == 0


def test_feat_missing_body(repo):
    msg = "feat(T2.1): thing\n\nTask: T2.1\nBy: Alparslan\n"
    r = run_hook(repo, msg)
    assert r.returncode == 1 and "body" in (r.stdout + r.stderr).lower()


def test_fix_missing_body(repo):
    msg = "fix(T2.1): thing\n\nTask: T2.1\nBy: Alparslan\n"
    assert run_hook(repo, msg).returncode == 1


def test_test_type_needs_no_body(repo):
    msg = "test(T2.1): cover thing\n\nTask: T2.1\nBy: Alparslan\n"
    assert run_hook(repo, msg).returncode == 0


def test_wrong_type(repo):
    msg = GOOD.replace("feat(", "feature(")
    assert run_hook(repo, msg).returncode == 1


def test_missing_task_trailer(repo):
    msg = "feat(T2.1): x\n\nbody\n\nBy: Alparslan\n"
    assert run_hook(repo, msg).returncode == 1


def test_task_not_matching_scope(repo):
    msg = GOOD.replace("Task: T2.1", "Task: T2.2")
    assert run_hook(repo, msg).returncode == 1


def test_by_not_matching_person(repo):
    msg = GOOD.replace("By: Alparslan", "By: Doruk")
    r = run_hook(repo, msg)
    assert r.returncode == 1 and "By" in (r.stdout + r.stderr)


def test_unknown_email(repo):
    assert run_hook(repo, GOOD, email="nobody@example.com").returncode == 1


def test_pending_email_does_not_count(repo):
    r = run_hook(repo, GOOD.replace("Alparslan", "Doruk"), email="(pending, set in T0.4D)")
    assert r.returncode == 1


def test_subject_too_long(repo):
    msg = "feat(T2.1): " + "x" * 70 + "\n\nbody\n\nTask: T2.1\nBy: Alparslan\n"
    assert run_hook(repo, msg).returncode == 1


def test_subject_exactly_72_ok(repo):
    subj = "feat(T2.1): " + "x" * (72 - len("feat(T2.1): "))
    msg = subj + "\n\nbody\n\nTask: T2.1\nBy: Alparslan\n"
    assert run_hook(repo, msg).returncode == 0


def test_plan_status_commit_allowed(repo):
    assert run_hook(repo, "plan: claim T2.1 (Doruk)\n").returncode == 0


def test_merge_allowed(repo):
    assert run_hook(repo, "Merge pull request #7 from x/y\n").returncode == 0


def test_revert_allowed(repo):
    assert run_hook(repo, 'Revert "feat(T2.1): x"\n').returncode == 0


def test_repo_scope_allowed(repo):
    msg = "chore(repo): add hook\n\nTask: repo\nBy: Alparslan\n"
    assert run_hook(repo, msg).returncode == 0


def test_suffix_task_id(repo):
    msg = "test(T5.1D): x\n\nTask: T5.1D\nBy: Alparslan\n"
    assert run_hook(repo, msg).returncode == 0


def test_utf8_name(repo):
    msg = GOOD.replace("By: Alparslan", "By: Yiğit Burak")
    r = run_hook(repo, msg, email="yigit@example.com", name="Yiğit Burak")
    assert r.returncode == 0, r.stdout + r.stderr


def test_failure_prints_template(repo):
    r = run_hook(repo, "bad message\n")
    assert r.returncode == 1 and "Task:" in (r.stdout + r.stderr)
