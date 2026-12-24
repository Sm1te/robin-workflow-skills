#!/usr/bin/env python3
"""
PreToolUse safety hook for Claude Code and Codex.
Blocks high-risk Git operations prohibited by Robin's global AGENTS.md:
  1. Force push (--force / -f / --force-with-lease / +refspec)
  2. git push / merge / rebase / cherry-pick targeting main or master
  3. git commit --amend on an already-pushed HEAD commit
  4. git add explicitly staging temporary handoff/evidence reports
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys


def split_shell_segments(cmd: str):
    """Split a shell command roughly on &&, ||, ;, | outside quotes."""
    segments = []
    cur = []
    quote = None
    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]
        if quote:
            cur.append(ch)
            if ch == quote and (i == 0 or cmd[i - 1] != "\\"):
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            cur.append(ch)
            i += 1
            continue
        if cmd[i : i + 2] in ("&&", "||"):
            segments.append("".join(cur).strip())
            cur = []
            i += 2
            continue
        if ch in (";", "|", "\n"):
            segments.append("".join(cur).strip())
            cur = []
            i += 1
            continue
        cur.append(ch)
        i += 1
    tail = "".join(cur).strip()
    if tail:
        segments.append(tail)
    return segments


def current_branch(cwd: str | None) -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=cwd or None,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
        return out.decode().strip()
    except Exception:
        return ""


def head_already_pushed(cwd: str | None) -> bool:
    try:
        rc = subprocess.call(
            ["git", "merge-base", "--is-ancestor", "HEAD", "@{u}"],
            cwd=cwd or None,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
        return rc == 0
    except Exception:
        return False


def check_git_tokens(tokens: list[str], cwd: str | None) -> str | None:
    # Find 'git' token (skipping env assignments or timeout/sudo prefixes)
    git_idx = None
    for idx, t in enumerate(tokens):
        if os.path.basename(t) == "git":
            git_idx = idx
            break
    if git_idx is None:
        return None

    # Skip global git flags like -C <dir>, -c k=v, --git-dir=...
    i = git_idx + 1
    repo_cwd = cwd
    while i < len(tokens):
        t = tokens[i]
        if t == "-C" and i + 1 < len(tokens):
            repo_cwd = tokens[i + 1]
            i += 2
        elif t in ("-c", "--git-dir", "--work-tree", "--namespace") and i + 1 < len(tokens):
            i += 2
        elif t.startswith("-"):
            i += 1
        else:
            break
    if i >= len(tokens):
        return None

    subcmd = tokens[i]
    rest = tokens[i + 1 :]
    non_flags = [t for t in rest if not t.startswith("-")]

    # Rule 1 & 2a: git push
    if subcmd == "push":
        for t in rest:
            if t in ("-f", "--force", "--force-with-lease") or t.startswith("--force-with-lease="):
                return "禁止 force push（-f / --force / --force-with-lease）。撤销已推送改动请用 git revert。"
        for ref in non_flags[1:] if len(non_flags) >= 2 else non_flags:
            if ref.startswith("+"):
                return f"禁止通过 '+' refspec（{ref}）强制覆盖远端历史。"
            target = ref.split(":")[-1]
            if target in ("main", "master", "refs/heads/main", "refs/heads/master"):
                return f"禁止用 git push 直接推送主干分支（{target}）。请推送 feature 分支后在 MR 页面合并。"
        # Bare `git push` or `git push origin` while on main/master
        if len(non_flags) <= 1:
            br = current_branch(repo_cwd)
            if br in ("main", "master"):
                return f"当前位于主干分支 {br}，禁止直接 git push。"

    # Rule 2b: git merge / rebase / cherry-pick while on main/master
    if subcmd in ("merge", "rebase", "cherry-pick"):
        br = current_branch(repo_cwd)
        if br in ("main", "master"):
            return f"当前位于主干分支 {br}，禁止直接执行 git {subcmd}。"
        if subcmd == "rebase" and any(t in ("main", "master") for t in non_flags[-1:]):
            pass  # rebasing a feature branch onto main is separate from mutating main; still watch pushed history

    # Rule 3: git commit --amend on already-pushed HEAD
    if subcmd == "commit" and "--amend" in rest:
        if head_already_pushed(repo_cwd):
            return "HEAD 已推送到远端追踪分支，禁止 git commit --amend 改写已推送历史。请追加新提交或 git revert。"

    # Rule 4: git add explicitly staging temporary handoff/evidence files
    if subcmd == "add":
        bad_patterns = (
            r"(^|/)evidence\.md$",
            r"(^|/)HANDOFF\.md$",
            r"(^|/)agent-handoffs/",
            r"^/tmp/",
        )
        for t in non_flags:
            for pat in bad_patterns:
                if re.search(pat, t, re.IGNORECASE):
                    return f"禁止将临时交接/验收报告文件（{t}）加入业务仓库暂存区。"

    return None


def inspect_command(cmd: str, cwd: str | None = None) -> str | None:
    for seg in split_shell_segments(cmd):
        if not seg:
            continue
        try:
            tokens = shlex.split(seg)
        except ValueError:
            tokens = seg.split()
        reason = check_git_tokens(tokens, cwd)
        if reason:
            return reason
    return None


def self_test() -> int:
    cases = [
        ("git push origin main", True),
        ("git push origin HEAD:master", True),
        ("git push --force origin feat/x", True),
        ("git push -f origin feat/x", True),
        ("git push --force-with-lease origin feat/x", True),
        ("git push origin +feat/x", True),
        ("git add /tmp/report.md", True),
        ("git add docs/work/t1/evidence.md", True),
        ("git status -sb && git diff origin/master..HEAD", False),
        ("git fetch origin master", False),
        ("git push origin feat/skill-v2", False),
        ("git log main..HEAD --oneline", False),
    ]
    failed = 0
    for cmd, should_block in cases:
        res = inspect_command(cmd, cwd="/tmp")
        blocked = res is not None
        ok = blocked == should_block
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] block={blocked} (expect {should_block}) | {cmd}")
        if not ok:
            failed += 1
    return 1 if failed else 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        return self_test()

    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except Exception:
        return 0

    tool_name = str(payload.get("tool_name") or payload.get("tool") or "")
    if tool_name and tool_name.lower() not in ("bash", "shell", "exec_command", "shell_command", "run_command"):
        return 0

    tool_input = payload.get("tool_input") or payload.get("input") or {}
    cmd = ""
    if isinstance(tool_input, dict):
        cmd = str(tool_input.get("command") or tool_input.get("cmd") or tool_input.get("CommandLine") or "")
    elif isinstance(tool_input, str):
        cmd = tool_input
    if not cmd:
        return 0

    cwd = payload.get("cwd") or os.getcwd()
    reason = inspect_command(cmd, cwd=cwd)
    if reason:
        msg = f"[git-guard] 已拦截高危 Git 操作：{reason}"
        print(json.dumps({
            "decision": "block",
            "reason": msg,
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": msg,
            },
        }, ensure_ascii=False))
        print(msg, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
