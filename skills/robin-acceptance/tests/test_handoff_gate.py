"""Targeted positive and negative CLI tests for skills/robin-acceptance/scripts/handoff_gate.py."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "handoff_gate.py"
TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc`\x00\x00"
    b"\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _run_gate(*args: str) -> tuple[int, dict[str, Any]]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    payload = json.loads(proc.stdout)
    return proc.returncode, payload


def _write_plan(
    path: Path,
    *,
    hard_heading: str = "## 1. 硬门槛",
    ppe: str = "否，本改动仅涉及本地 CLI 规则与结构校验",
    hard_gates: str | None = None,
    out_of_scope: str = "- 线上灰度错误率 < 0.1%（仅生产可证，交 robin-release）",
) -> Path:
    gates = hard_gates or (
        "1. CLI 入口 → 运行 `lock` 与 `check-handoff` → 输出合法 JSON 与退出码 0，独立读回 sha256 一致 → 坏实现漏验 hash ｜ pytest\n"
        "2. Auth/权限边界 → 未授权写操作直调 → 返回退出码 3 且零发送 → 坏实现静默放行 ｜ pytest\n"
    )
    content = f"""# 本期验收清单

{hard_heading}
{gates}
## 2. 观察项
- 首次执行耗时（无历史基线，仅记数）

## 3. 老功能回归
- 原有只读冒烟不退化（关联硬门槛 1）

## 4. 上不上 PPE
- {ppe}

## 5. 本期不测
{out_of_scope}
"""
    path.write_text(content, encoding="utf-8")
    return path


def _make_git_repo_with_remote(root: Path, branch: str = "feat/demo-change") -> tuple[Path, Path, str]:
    remote = root / "remote.git"
    repo = root / "repo"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
    subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "symbolic-ref", "HEAD", "refs/heads/main"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "tester@example.com"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Tester"], check=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", str(remote)], check=True)
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "push", "-u", "origin", "main"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "checkout", "-b", branch], check=True, capture_output=True)
    (repo / "feature.txt").write_text("v1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "feature.txt"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "feat v1"], check=True, capture_output=True)
    sha = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    return repo, remote, sha


def _write_doctor_result(
    path: Path,
    *,
    target: str = "ppe",
    env: str = "ppe_demo",
    expect_sha: str = "aaaaaaa1234",
    git_sha: str = "aaaaaaa1234",
    exit_code: int = 0,
    outcome: str = "passed",
    version_endpoint: str = "available",
) -> Path:
    payload = {
        "scenario": "doctor",
        "run_id": "20261210T000000Z-abc123",
        "target": target,
        "env": env,
        "outcome": outcome,
        "exit_code": exit_code,
        "checks": [
            {"name": "lane", "outcome": "passed", "detail": f"泳道 {env} 集群可用", "data": {}},
            {
                "name": "version",
                "outcome": "passed" if exit_code == 0 else "unverified",
                "detail": "git_sha 已核对",
                "data": {
                    "version_endpoint": version_endpoint,
                    "git_sha": git_sha,
                    "expect_sha": expect_sha,
                    "clusters": {
                        "default": {"git_sha": git_sha, "env": env, "cluster": "default"},
                        "eval": {"git_sha": git_sha, "env": env, "cluster": "eval"},
                    },
                },
            },
        ],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _write_sqlite_db(path: Path, label: str) -> Path:
    conn = sqlite3.connect(str(path))
    try:
        conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, label TEXT NOT NULL)")
        conn.execute("INSERT INTO items (id, label) VALUES (1, ?)", (label,))
        conn.commit()
    finally:
        conn.close()
    return path


def _write_ui_artifact(path: Path, label: str, screenshot: Path | None = None) -> Path:
    payload: dict[str, Any] = {
        "url": "http://127.0.0.1:4180/#/items/1",
        "viewport": {"width": 1440, "height": 900},
        "dom": {"selector": "[data-testid='item-label']", "text": label, "visible": True},
        "console_errors": [],
    }
    if screenshot is not None:
        payload["screenshot"] = str(screenshot)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _write_db_json_artifact(path: Path, label: str) -> Path:
    payload = {
        "engine": "sqlite",
        "query": "SELECT id, label FROM items WHERE id = 1",
        "rows": [{"id": 1, "label": label}],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def test_lock_and_verify_plan_supports_must_pass_heading_and_stable_ids(tmp_path: Path):
    """Observation (1): approved five-section checklist using '## 必须通过' with 1. ... items passes with stable IDs."""
    plan = tmp_path / "acceptance-plan.md"
    plan.write_text(
        """# 验收清单：标签持久化

## 必须通过
1. Chromium DOM 在详情页渲染标签 `cobalt-73`（对象：item 1 → 刷新页面 → `[data-testid='item-label']` 可见 `cobalt-73` ｜ Playwright）
2. SQLite 数据表 `items` 独立读回 `label = cobalt-73`（坏实现仅存内存 ｜ sqlite3 只读查询）

## 观察项
- 详情页首次渲染耗时（无历史基线，仅记数）

## 回归范围
- 列表页筛选不退化

## 上不上 PPE
- 否，本地 Chromium + SQLite 即可完整覆盖

## 本期不测
- 线上灰度告警（仅生产可证，交 robin-release）
""",
        encoding="utf-8",
    )
    digest = hashlib.sha256(plan.read_bytes()).hexdigest()
    sha_file = tmp_path / "acceptance-plan.sha256"
    sha_file.write_text(f"{digest}  {plan.name}\n", encoding="utf-8")

    code_v, verified = _run_gate("verify-plan", str(plan), "--sha256-file", str(sha_file))
    assert code_v == 0
    assert verified["sha256"] == digest
    assert verified["hard_gate_ids"] == ["1", "2"]
    assert verified["ppe_required"] is False
    assert verified["plan_production_only_items"] == ["线上灰度告警（仅生产可证，交 robin-release）"]

    # Lock also works and tampering invalidates digest -> exit 2 (unverified)
    code_l, locked = _run_gate("lock", str(plan))
    assert code_l == 0 and locked["hard_gate_ids"] == ["1", "2"]
    plan.write_text(plan.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
    code_bad, bad = _run_gate("verify-plan", str(plan))
    assert code_bad == 2 and bad["outcome"] == "unverified"

    # Duplicate hard-gate IDs are rejected (unverified)
    dup_plan = _write_plan(
        tmp_path / "dup.md",
        hard_heading="## 必须通过",
        hard_gates="1. Chromium 检查 A\n1. SQLite 检查 B\n",
    )
    code_dup, dup_res = _run_gate("lock", str(dup_plan))
    assert code_dup == 2 and "duplicate" in dup_res["error"].lower()


def test_rejects_in_repo_plan_and_unresolved_placeholders(tmp_path: Path):
    repo, _, _ = _make_git_repo_with_remote(tmp_path)
    in_repo_plan = _write_plan(repo / "acceptance-plan.md")
    code, payload = _run_gate("lock", str(in_repo_plan))
    assert code == 3 and "outside any Git repository" in payload["error"]

    off_repo_tbd = _write_plan(tmp_path / "tbd-plan.md", hard_gates="1. 待定：等确认后再补\n")
    code_tbd, payload_tbd = _run_gate("lock", str(off_repo_tbd))
    assert code_tbd == 2 and payload_tbd["outcome"] == "unverified"


def test_local_handoff_remote_push_stale_sha_and_reviewer_isolation(tmp_path: Path):
    repo, _, sha_v1 = _make_git_repo_with_remote(tmp_path, branch="feat/local-accept")
    handoff_dir = tmp_path / "handoff"
    handoff_dir.mkdir()
    plan = _write_plan(handoff_dir / "acceptance-plan.md", ppe="否，本地 CLI 足以覆盖")
    _, locked = _run_gate("lock", str(plan))

    handoff_path = handoff_dir / "handoff.json"
    handoff_data = {
        "status": "READY_FOR_VERIFICATION",
        "requirement": "Enforce acceptance handoff workflow",
        "plan_path": str(plan),
        "plan_sha256": locked["sha256"],
        "repo": str(repo),
        "branch": "feat/local-accept",
        "candidate_sha": sha_v1,
        "acceptance_target": "local",
        "executor_scripts": [str(handoff_dir / "scenario_impl.py")],
        "executor_evidence": [str(handoff_dir / "impl_result.json")],
        "executor_notes": "do not leak to phase-1 reviewer",
    }
    handoff_path.write_text(json.dumps(handoff_data, indent=2), encoding="utf-8")

    code, res = _run_gate(
        "check-handoff", str(handoff_path), "--repo", str(repo), "--expect-sha", sha_v1, "--reviewer-view"
    )
    assert code == 0
    brief = res["reviewer_brief"]
    assert brief["acceptance_target"] == "local"
    assert "executor_scripts" not in brief and "executor_evidence" not in brief and "executor_notes" not in brief
    assert set(res["stripped_executor_fields"]) == {"executor_scripts", "executor_evidence", "executor_notes"}

    # Unpushed commit fails --remote check -> exit 2 (unverified)
    code_unpushed, res_unpushed = _run_gate(
        "check-handoff", str(handoff_path), "--repo", str(repo), "--remote", "origin"
    )
    assert code_unpushed == 2 and "not pushed" in res_unpushed["error"]

    # After pushing feature branch, --remote check passes
    subprocess.run(
        ["git", "-C", str(repo), "push", "-u", "origin", "feat/local-accept"], check=True, capture_output=True
    )
    code_pushed, _ = _run_gate("check-handoff", str(handoff_path), "--repo", str(repo), "--remote", "origin")
    assert code_pushed == 0

    # New commit produces new SHA -> old handoff immediately invalidated (exit 2)
    (repo / "feature.txt").write_text("v2\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "feature.txt"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "feat v2"], check=True, capture_output=True)
    sha_v2 = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    code_stale, res_stale = _run_gate("check-handoff", str(handoff_path), "--repo", str(repo))
    assert code_stale == 2 and "invalidates old handoff" in res_stale["error"]
    code_stale_flag, _ = _run_gate("check-handoff", str(handoff_path), "--expect-sha", sha_v2)
    assert code_stale_flag == 2


def test_ppe_handoff_requires_doctor_expect_sha_exit_0(tmp_path: Path):
    handoff_dir = tmp_path / "ppe_handoff"
    handoff_dir.mkdir()
    plan = _write_plan(handoff_dir / "acceptance-plan.md", ppe="是，改动命中后端路由")
    _, locked = _run_gate("lock", str(plan))

    sha = "aaaaaaa1234"
    doctor_ok = _write_doctor_result(handoff_dir / "doctor_ok.json", env="ppe_demo", expect_sha=sha, git_sha=sha)
    handoff_path = handoff_dir / "handoff.json"

    def write_handoff(**overrides: Any) -> None:
        base = {
            "status": "READY_FOR_VERIFICATION",
            "requirement": "Backend API change",
            "plan_path": str(plan),
            "plan_sha256": locked["sha256"],
            "branch": "feat/api-change",
            "candidate_sha": sha,
            "acceptance_target": "ppe",
            "lane": "ppe_demo",
            "doctor_result": str(doctor_ok),
        }
        base.update(overrides)
        handoff_path.write_text(json.dumps(base, indent=2), encoding="utf-8")

    write_handoff(acceptance_target="local", lane="", doctor_result="")
    assert _run_gate("check-handoff", str(handoff_path))[0] == 2

    write_handoff()
    code, res = _run_gate("check-handoff", str(handoff_path), "--expect-sha", sha)
    assert code == 0 and res["reviewer_brief"]["doctor_verified"]["exit_code"] == 0

    doc_no_expect = _write_doctor_result(handoff_dir / "doctor_no_expect.json", expect_sha="")
    write_handoff(doctor_result=str(doc_no_expect))
    assert _run_gate("check-handoff", str(handoff_path))[0] == 2

    doc_wrong_env = _write_doctor_result(handoff_dir / "doctor_wrong_env.json", env="ppe_other")
    write_handoff(doctor_result=str(doc_wrong_env))
    assert _run_gate("check-handoff", str(handoff_path))[0] == 2

    doc_fail = _write_doctor_result(handoff_dir / "doctor_fail.json", exit_code=2, outcome="unverified")
    write_handoff(doctor_result=str(doc_fail))
    assert _run_gate("check-handoff", str(handoff_path))[0] == 2


@pytest.mark.parametrize(
    ("target", "lane"),
    [("staging", "staging-2"), ("preview", "pr-481"), ("preprod", "preprod"), ("ppe", "ppe_demo")],
)
def test_every_preprod_target_needs_doctor_and_binds_verdict(tmp_path: Path, target: str, lane: str):
    """All pre-production names share one contract: doctor evidence, lane match, and verdict binding."""
    sha = "aaaaaaa1234"
    plan = tmp_path / "acceptance-plan.md"
    _write_plan(plan, ppe="是，改动命中后端路由", hard_gates="1. CLI 命令行退出码为 0\n", out_of_scope="- 历史样式")
    plan.write_text(
        plan.read_text(encoding="utf-8").replace("## 4. 上不上 PPE", f"## 4. 上不上 {target}"), encoding="utf-8"
    )
    code, locked = _run_gate("lock", str(plan))
    assert code == 0 and locked["ppe_required"] is True

    doctor = _write_doctor_result(tmp_path / "doctor.json", target=target, env=lane, expect_sha=sha, git_sha=sha)
    handoff_path = tmp_path / "handoff.json"

    def check(**overrides: Any) -> tuple[int, dict[str, Any]]:
        handoff = {
            "status": "READY_FOR_VERIFICATION",
            "requirement": "Backend API change",
            "plan_path": str(plan),
            "plan_sha256": locked["sha256"],
            "branch": "feat/api-change",
            "candidate_sha": sha,
            "acceptance_target": target,
            "lane": lane,
            "doctor_result": str(doctor),
        }
        handoff.update(overrides)
        handoff_path.write_text(json.dumps(handoff), encoding="utf-8")
        return _run_gate("check-handoff", str(handoff_path), "--expect-sha", sha)

    assert check(acceptance_target="local")[0] == 2
    assert check(doctor_result="")[0] == 2
    assert check(lane="")[0] == 2
    assert check(lane="another-env")[0] == 2
    assert check(acceptance_target="production")[0] == 3
    code, res = check()
    assert code == 0
    assert (res["reviewer_brief"]["acceptance_target"], res["reviewer_brief"]["lane"]) == (target, lane)

    artifact = tmp_path / "cli.json"
    artifact.write_text(json.dumps({"command": "demo --check", "exit_code": 0, "output": "ok"}), encoding="utf-8")
    verdict_path = tmp_path / "verdict.json"

    def verdict(**overrides: Any) -> int:
        data = {
            "outcome": "passed",
            "candidate_sha": sha,
            "plan_sha256": locked["sha256"],
            "acceptance_target": target,
            "lane": lane,
            "independent_evidence_recorded_before_reconcile": True,
            "independent_evidence_paths": [str(artifact)],
            "items": [
                {
                    "id": "1",
                    "surface": "cli",
                    "status": "passed",
                    "artifact": str(artifact),
                    "observed_path": "exit_code",
                    "expected": 0,
                }
            ],
        }
        data.update(overrides)
        verdict_path.write_text(json.dumps(data), encoding="utf-8")
        return _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))[0]

    assert verdict() == 0
    assert verdict(lane="another-env") == 2
    assert verdict(acceptance_target="local") == 2


@pytest.mark.parametrize("target", ["staging", "preview", "preprod", "ppe"])
@pytest.mark.parametrize(
    ("template", "expected"),
    [
        ("部署到 {t} 环境实测后端路由。", True),
        ("Deploy to {t} and run the API checks.", True),
        ("本机运行，不部署 {t}。", False),
        ("本地或 {t} 验证。", None),
    ],
)
def test_environment_section_accepts_every_preprod_name(
    tmp_path: Path, target: str, template: str, expected: bool | None
):
    plan = tmp_path / "plan.md"
    plan.write_text(
        f"## 必须通过\n1. CLI 命令行退出码为 0\n\n## 环境与方法\n{template.format(t=target)}\n", encoding="utf-8"
    )
    code, res = _run_gate("lock", str(plan))
    if expected is None:
        assert code == 2 and res["outcome"] == "unverified"
    else:
        assert code == 0 and res["ppe_required"] is expected


def test_config_center_wording_requires_defaults_surface(tmp_path: Path):
    plan = _write_plan(tmp_path / "plan.md", hard_gates="1. 配置中心打开动态开关后，新进程读到新值\n")
    _, locked = _run_gate("lock", str(plan))
    handoff = {
        "status": "READY_FOR_VERIFICATION",
        "requirement": "Feature switch rollout",
        "plan_path": str(plan),
        "plan_sha256": locked["sha256"],
        "branch": "feat/switch",
        "candidate_sha": "aaaaaaa1234",
        "acceptance_target": "local",
    }
    handoff_path = tmp_path / "handoff.json"
    handoff_path.write_text(json.dumps(handoff), encoding="utf-8")
    code, res = _run_gate("check-handoff", str(handoff_path))
    assert code == 0 and res["reviewer_brief"]["required_surfaces"] == {"1": ["defaults"]}


def test_verdict_binds_exact_plan_digest_and_candidate_sha(tmp_path: Path):
    """Observation (2): changing cobalt-73 -> magenta-99 and updating handoff digest invalidates old verdict."""
    plan = _write_plan(
        tmp_path / "acceptance-plan.md",
        hard_heading="## 必须通过",
        hard_gates=("1. Chromium DOM 显示标签 cobalt-73\n2. SQLite 数据表 items 持久化 label=cobalt-73\n"),
        out_of_scope="- 历史旧样式（本期不做）",
    )
    _, lock_v1 = _run_gate("lock", str(plan))
    sha = "1234567abcdef"
    shot = tmp_path / "badge.png"
    shot.write_bytes(TINY_PNG)
    ui_art = _write_ui_artifact(tmp_path / "ui.json", "cobalt-73", screenshot=shot)
    db_art = _write_sqlite_db(tmp_path / "app.sqlite", "cobalt-73")

    handoff_path = tmp_path / "handoff.json"
    handoff_data = {
        "status": "READY_FOR_VERIFICATION",
        "requirement": "Label rendering & persistence",
        "plan_path": str(plan),
        "plan_sha256": lock_v1["sha256"],
        "branch": "feat/label",
        "candidate_sha": sha,
        "acceptance_target": "local",
    }
    handoff_path.write_text(json.dumps(handoff_data, indent=2), encoding="utf-8")

    verdict_path = tmp_path / "verdict.json"
    verdict_data = {
        "outcome": "passed",
        "candidate_sha": sha,
        "plan_sha256": lock_v1["sha256"],
        "acceptance_target": "local",
        "independent_evidence_recorded_before_reconcile": True,
        "independent_evidence_paths": [str(ui_art), str(db_art)],
        "items": [
            {
                "id": "1",
                "surface": "ui",
                "status": "passed",
                "artifact": str(ui_art),
                "observed_path": "dom.text",
                "expected": "cobalt-73",
            },
            {
                "id": "2",
                "surface": "data",
                "status": "passed",
                "artifact": str(db_art),
                "query": "SELECT label FROM items WHERE id = 1",
                "observed_path": "rows.0.label",
                "expected": "cobalt-73",
            },
        ],
    }
    verdict_path.write_text(json.dumps(verdict_data, indent=2), encoding="utf-8")

    # Exact match passes (real Chromium DOM JSON + real SQLite readback!)
    code_ok, res_ok = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_ok == 0 and res_ok["evidence_coverage"] == "2/2"

    # Mutate plan cobalt-73 -> magenta-99, re-lock, update handoff digest: old verdict MUST fail as unverified (exit 2)
    plan.write_text(plan.read_text(encoding="utf-8").replace("cobalt-73", "magenta-99"), encoding="utf-8")
    _, lock_v2 = _run_gate("lock", str(plan))
    assert lock_v2["sha256"] != lock_v1["sha256"]
    handoff_data["plan_sha256"] = lock_v2["sha256"]
    handoff_path.write_text(json.dumps(handoff_data, indent=2), encoding="utf-8")

    code_stale_plan, res_stale_plan = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_stale_plan == 2 and "plan_sha256" in res_stale_plan["error"]

    # Missing plan_sha256 in verdict -> exit 2 (unverified)
    verdict_no_digest = dict(verdict_data)
    verdict_no_digest.pop("plan_sha256")
    verdict_path.write_text(json.dumps(verdict_no_digest, indent=2), encoding="utf-8")
    assert _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))[0] == 2

    # Even if someone bumps plan_sha256 and expected to magenta-99 without re-running Chromium/SQLite -> exit 1 (failed)
    verdict_stale_obs = json.loads(json.dumps(verdict_data))
    verdict_stale_obs["plan_sha256"] = lock_v2["sha256"]
    verdict_stale_obs["items"][0]["expected"] = "magenta-99"
    verdict_stale_obs["items"][1]["expected"] = "magenta-99"
    verdict_path.write_text(json.dumps(verdict_stale_obs, indent=2), encoding="utf-8")
    code_mismatch, res_mismatch = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_mismatch == 1 and res_mismatch["outcome"] == "failed" and res_mismatch["failed_ids"] == ["1", "2"]


def test_surface_specific_artifacts_reject_http_ok_and_self_declared_pass(tmp_path: Path):
    """Observation (3): real Chromium DOM + SQLite pass; HTTP {ok:true} for UI+DB returns 2; real mismatch returns 1."""
    plan = _write_plan(
        tmp_path / "acceptance-plan.md",
        hard_heading="## 必须通过",
        hard_gates=("1. Chromium DOM 显示标签 magenta-99\n2. SQLite 数据表 items 读回 label=magenta-99\n"),
        out_of_scope="- 无生产遗留",
    )
    _, locked = _run_gate("lock", str(plan))
    sha = "abcdef123456"
    exec_ev = tmp_path / "exec_evidence.json"
    exec_ev.write_text(json.dumps({"ok": True}), encoding="utf-8")
    handoff_path = tmp_path / "handoff.json"
    handoff_path.write_text(
        json.dumps(
            {
                "status": "READY_FOR_VERIFICATION",
                "requirement": "UI + DB readbacks",
                "plan_path": str(plan),
                "plan_sha256": locked["sha256"],
                "branch": "feat/surface-check",
                "candidate_sha": sha,
                "acceptance_target": "local",
                "executor_evidence": [str(exec_ev)],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # Positive: real Chromium DOM JSON + structured SQLite JSON readback -> exit 0
    ui_art = _write_ui_artifact(tmp_path / "a.json", "magenta-99")  # neutral filename: no path-name reliance
    db_art = _write_db_json_artifact(tmp_path / "b.json", "magenta-99")
    verdict_path = tmp_path / "verdict.json"

    def write_verdict(items: list[dict[str, Any]], ev_paths: list[str], **extra: Any) -> None:
        data: dict[str, Any] = {
            "outcome": "passed",
            "candidate_sha": sha,
            "plan_sha256": locked["sha256"],
            "acceptance_target": "local",
            "independent_evidence_recorded_before_reconcile": True,
            "independent_evidence_paths": ev_paths,
            "items": items,
        }
        data.update(extra)
        verdict_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    write_verdict(
        [
            {
                "id": "1",
                "surface": "ui",
                "status": "passed",
                "artifact": str(ui_art),
                "observed_path": "dom.text",
                "expected": "magenta-99",
            },
            {
                "id": "2",
                "surface": "data",
                "status": "passed",
                "artifact": str(db_art),
                "observed_path": "rows.0.label",
                "expected": "magenta-99",
            },
        ],
        [str(ui_art), str(db_art)],
    )
    assert _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))[0] == 0

    # Negative 3a: Single HTTP {ok: true} artifact (even with misleading filename!) for both UI and DB -> exit 2
    http_ok = tmp_path / "chromium-dom-sqlite-evidence.json"
    http_ok.write_text(json.dumps({"ok": True}), encoding="utf-8")
    write_verdict(
        [
            {"id": "1", "surface": "ui", "status": "passed", "artifact": str(http_ok), "expected": True},
            {"id": "2", "surface": "data", "status": "passed", "artifact": str(http_ok), "expected": True},
        ],
        [str(http_ok)],
    )
    code_ok_fake, res_ok_fake = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_ok_fake == 2 and res_ok_fake["outcome"] == "unverified" and res_ok_fake["unverified_ids"] == ["1", "2"]

    # Negative 3b: Full HTTP response artifact submitted as api for UI/DB checklist items -> rejected by checklist surface requirement (exit 2)
    full_http = tmp_path / "http_capture.json"
    full_http.write_text(
        json.dumps({"method": "POST", "path": "/api/items", "status_code": 200, "body": {"ok": True}}),
        encoding="utf-8",
    )
    write_verdict(
        [
            {
                "id": "1",
                "surface": "api",
                "status": "passed",
                "artifact": str(full_http),
                "observed_path": "body.ok",
                "expected": True,
            },
            {
                "id": "2",
                "surface": "api",
                "status": "passed",
                "artifact": str(full_http),
                "observed_path": "body.ok",
                "expected": True,
            },
        ],
        [str(full_http)],
    )
    code_downgrade, res_downgrade = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_downgrade == 2 and res_downgrade["unverified_ids"] == ["1", "2"]

    # Negative 3c: Hybrid artifact reused across ui and data -> rejected (exit 2)
    hybrid = tmp_path / "hybrid.json"
    hybrid.write_text(
        json.dumps(
            {
                "url": "http://127.0.0.1:4180/#/items/1",
                "dom": {"selector": "[data-testid='item-label']", "text": "magenta-99"},
                "engine": "sqlite",
                "query": "SELECT label FROM items",
                "rows": [{"label": "magenta-99"}],
            }
        ),
        encoding="utf-8",
    )
    write_verdict(
        [
            {
                "id": "1",
                "surface": "ui",
                "status": "passed",
                "artifact": str(hybrid),
                "observed_path": "dom.text",
                "expected": "magenta-99",
            },
            {
                "id": "2",
                "surface": "data",
                "status": "passed",
                "artifact": str(hybrid),
                "observed_path": "rows.0.label",
                "expected": "magenta-99",
            },
        ],
        [str(hybrid)],
    )
    code_reuse, res_reuse = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_reuse == 2 and res_reuse["unverified_ids"] == ["2"]

    # Negative 3d: Reusing executor evidence violates isolation -> exit 2
    write_verdict(
        [
            {
                "id": "1",
                "surface": "ui",
                "status": "passed",
                "artifact": str(ui_art),
                "expected": {"text": "magenta-99"},
            },
            {
                "id": "2",
                "surface": "data",
                "status": "passed",
                "artifact": str(db_art),
                "expected": {"label": "magenta-99"},
            },
        ],
        [str(exec_ev)],
    )
    code_iso, res_iso = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_iso == 2 and "isolation violation" in res_iso["error"]

    # Negative 3e: Valid artifact with real observed mismatch -> exit 1 (failed), even when self-declared passed
    bad_ui = _write_ui_artifact(tmp_path / "bad_ui.json", "cobalt-73")
    write_verdict(
        [
            {
                "id": "1",
                "surface": "ui",
                "status": "passed",
                "artifact": str(bad_ui),
                "observed_path": "dom.text",
                "expected": "magenta-99",
            },
            {
                "id": "2",
                "surface": "data",
                "status": "passed",
                "artifact": str(db_art),
                "observed_path": "rows.0.label",
                "expected": "magenta-99",
            },
        ],
        [str(bad_ui), str(db_art)],
    )
    code_fail, res_fail = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_fail == 1 and res_fail["outcome"] == "failed" and res_fail["failed_ids"] == ["1"]


def test_required_production_only_handoff_enforced_separately_from_feature_correctness(tmp_path: Path):
    """Observation (4): missing declared production-only item returns 2; release observations stay non-blocking."""
    plan = _write_plan(
        tmp_path / "acceptance-plan.md",
        hard_heading="## 必须通过",
        hard_gates="1. Auth 未授权直调服务端写入返回 403\n",
        out_of_scope=(
            "- 线上灰度错误率 < 0.1%（仅生产可证，交 robin-release）\n"
            "- 生产 `配置中心` 灰度开关命中核验（仅生产可证，交 robin-release）\n"
        ),
    )
    _, locked = _run_gate("lock", str(plan))
    sha = "feedface1234"
    auth_art = tmp_path / "auth_403.json"
    auth_art.write_text(
        json.dumps(
            {
                "actor": "viewer@example.com",
                "method": "POST",
                "path": "/api/items",
                "status_code": 403,
                "state_unchanged": True,
            }
        ),
        encoding="utf-8",
    )
    handoff_path = tmp_path / "handoff.json"
    handoff_path.write_text(
        json.dumps(
            {
                "status": "READY_FOR_VERIFICATION",
                "requirement": "Auth enforcement with prod gray rollout checks",
                "plan_path": str(plan),
                "plan_sha256": locked["sha256"],
                "branch": "feat/auth-prod",
                "candidate_sha": sha,
                "acceptance_target": "local",
                "production_only_items": ["线上灰度错误率 < 0.1%", "生产 配置中心 灰度开关命中核验"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    verdict_path = tmp_path / "verdict.json"
    base_verdict: dict[str, Any] = {
        "outcome": "passed",
        "candidate_sha": sha,
        "plan_sha256": locked["sha256"],
        "acceptance_target": "local",
        "independent_evidence_recorded_before_reconcile": True,
        "independent_evidence_paths": [str(auth_art)],
        "items": [
            {
                "id": "1",
                "surface": "auth",
                "status": "passed",
                "artifact": str(auth_art),
                "expected": {"status_code": 403, "state_unchanged": True},
            }
        ],
        "release_observations": [{"metric": "p95_latency_ms", "value": 142, "note": "no historical baseline"}],
    }

    # Missing production_only_handoff -> feature_outcome passed, release_handoff_outcome unverified, exit 2
    verdict_path.write_text(json.dumps(base_verdict, indent=2), encoding="utf-8")
    code_miss, res_miss = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_miss == 2
    assert res_miss["feature_outcome"] == "passed"
    assert res_miss["release_handoff_outcome"] == "unverified"
    assert len(res_miss["missing_production_only_items"]) == 2

    # Partial production_only_handoff (missing 1 item) -> exit 2
    partial = dict(base_verdict)
    partial["production_only_handoff"] = {
        "target_skill": "robin-release",
        "items": ["线上灰度错误率 < 0.1%"],
    }
    verdict_path.write_text(json.dumps(partial, indent=2), encoding="utf-8")
    code_part, res_part = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_part == 2
    assert res_part["feature_outcome"] == "passed"
    assert res_part["release_handoff_outcome"] == "unverified"
    assert res_part["missing_production_only_items"] == ["生产 配置中心 灰度开关命中核验"]

    # Wrong target_skill -> exit 3 (usage error)
    wrong_skill = dict(base_verdict)
    wrong_skill["production_only_handoff"] = {
        "target_skill": "robin-implement",
        "items": ["线上灰度错误率 < 0.1%", "生产 配置中心 灰度开关命中核验"],
    }
    verdict_path.write_text(json.dumps(wrong_skill, indent=2), encoding="utf-8")
    assert _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))[0] == 3

    # Complete production_only_handoff + non-blocking release_observations -> exit 0
    complete = dict(base_verdict)
    complete["production_only_handoff"] = {
        "target_skill": "robin-release",
        "items": ["线上灰度错误率 < 0.1%", "生产 配置中心 灰度开关命中核验"],
    }
    verdict_path.write_text(json.dumps(complete, indent=2), encoding="utf-8")
    code_ok, res_ok = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_ok == 0
    assert res_ok["feature_outcome"] == "passed"
    assert res_ok["release_handoff_outcome"] == "passed"
    assert res_ok["evidence_coverage"] == "1/1"
    assert len(res_ok["release_observations"]) == 1

    # Feature mismatch stays failed (exit 1) even when release handoff is missing (kept separate)
    bad_auth = tmp_path / "auth_200.json"
    bad_auth.write_text(
        json.dumps({"actor": "viewer@example.com", "method": "POST", "path": "/api/items", "status_code": 200}),
        encoding="utf-8",
    )
    feature_fail = dict(base_verdict)
    feature_fail["independent_evidence_paths"] = [str(bad_auth)]
    feature_fail["items"] = [
        {"id": "1", "surface": "auth", "status": "passed", "artifact": str(bad_auth), "expected": {"status_code": 403}}
    ]
    verdict_path.write_text(json.dumps(feature_fail, indent=2), encoding="utf-8")
    code_ff, res_ff = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_ff == 1
    assert res_ff["feature_outcome"] == "failed"
    assert res_ff["release_handoff_outcome"] == "unverified"


def test_defaults_cli_api_artifacts_and_unusable_evidence(tmp_path: Path):
    """Positive & negative coverage for defaults, cli, api surfaces and corrupt/missing artifacts."""
    plan = _write_plan(
        tmp_path / "acceptance-plan.md",
        hard_heading="## 必须通过",
        hard_gates=(
            "1. Defaults 配置生效：目标进程加载 timeout_s=30\n"
            "2. CLI 命令行入口退出码 0\n"
            "3. HTTP API 返回状态 200 且读回 count=2\n"
        ),
        out_of_scope="- 无生产遗留",
    )
    _, locked = _run_gate("lock", str(plan))
    sha = "cafebabe9999"
    handoff_path = tmp_path / "handoff.json"
    handoff_path.write_text(
        json.dumps(
            {
                "status": "READY_FOR_VERIFICATION",
                "requirement": "defaults + cli + api",
                "plan_path": str(plan),
                "plan_sha256": locked["sha256"],
                "branch": "feat/multi-surface",
                "candidate_sha": sha,
                "acceptance_target": "local",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    def_art = tmp_path / "def.json"
    def_art.write_text(json.dumps({"target_process": "worker-1", "key": "timeout_s", "observed": 30}), encoding="utf-8")
    cli_art = tmp_path / "cli.json"
    cli_art.write_text(
        json.dumps({"command": "handoff_gate.py --help", "exit_code": 0, "output": "ok"}), encoding="utf-8"
    )
    api_art = tmp_path / "api.json"
    api_art.write_text(
        json.dumps({"method": "GET", "path": "/api/items", "status_code": 200, "body": {"count": 2}}), encoding="utf-8"
    )
    verdict_path = tmp_path / "verdict.json"
    verdict_path.write_text(
        json.dumps(
            {
                "outcome": "passed",
                "candidate_sha": sha,
                "plan_sha256": locked["sha256"],
                "acceptance_target": "local",
                "independent_evidence_recorded_before_reconcile": True,
                "independent_evidence_paths": [str(def_art), str(cli_art), str(api_art)],
                "items": [
                    {"id": "1", "surface": "defaults", "status": "passed", "artifact": str(def_art), "expected": 30},
                    {
                        "id": "2",
                        "surface": "cli",
                        "status": "passed",
                        "artifact": str(cli_art),
                        "observed_path": "exit_code",
                        "expected": 0,
                    },
                    {
                        "id": "3",
                        "surface": "api",
                        "status": "passed",
                        "artifact": str(api_art),
                        "expected": {"status_code": 200, "body": {"count": 2}},
                    },
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    code_ok, res_ok = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_ok == 0 and res_ok["evidence_coverage"] == "3/3"

    # Unusable / non-JSON artifact -> exit 2 (unverified)
    corrupt = tmp_path / "plain.txt"
    corrupt.write_text("passed!", encoding="utf-8")
    bad_verdict = json.loads(verdict_path.read_text(encoding="utf-8"))
    bad_verdict["items"][0]["artifact"] = str(corrupt)
    bad_verdict["independent_evidence_paths"] = [str(corrupt), str(cli_art), str(api_art)]
    verdict_path.write_text(json.dumps(bad_verdict, indent=2), encoding="utf-8")
    code_bad, res_bad = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))
    assert code_bad == 2 and res_bad["unverified_ids"] == ["1"]


def test_environment_section_local_execution_and_ambiguous_rejection(tmp_path: Path):
    """R2 Defect (1): accept explicit local under 环境与方法 without PPE heading; reject ambiguous environments."""
    local_plan = tmp_path / "env-local.md"
    local_plan.write_text(
        """# 独立验收交接

## 必须通过
1. 独立验证本地 CLI 退出码与输出。

## 观察项
- 记录执行耗时。

## 相邻回归
- 保持已有权限边界。

## 环境与方法
Hub 本机、隔离候选副本、新会话和仓外测试对象。使用受控环境证据验证 PPE 判定，禁止发布、合并、真实发信或变更共享泳道。

## 本期不测
- 共享库上线另按已有权限决定。
""",
        encoding="utf-8",
    )
    code_l, locked = _run_gate("lock", str(local_plan))
    assert code_l == 0 and locked["ppe_required"] is False
    code_v, verified = _run_gate("verify-plan", str(local_plan))
    assert code_v == 0 and verified["ppe_required"] is False

    # Explicit PPE deployment under 环境与方法 -> ppe_required is True
    ppe_plan = tmp_path / "env-ppe.md"
    ppe_plan.write_text(
        local_plan.read_text(encoding="utf-8").replace(
            "Hub 本机、隔离候选副本、新会话和仓外测试对象。使用受控环境证据验证 PPE 判定，禁止发布、合并、真实发信或变更共享泳道。",
            "部署到 PPE 泳道 ppe_agent_iteration 实测后端路由。",
        ),
        encoding="utf-8",
    )
    code_ppe, res_ppe = _run_gate("lock", str(ppe_plan))
    assert code_ppe == 0 and res_ppe["ppe_required"] is True

    # Ambiguous environments MUST still be rejected with exit 2 (unverified)
    for idx, env_text in enumerate(
        [
            "常规测试环境运行。",
            "本地或部署到 PPE 泳道验证。",
            "本机运行并部署到 PPE 泳道 ppe_demo 实测。",
            "环境待定，视情况选择。",
        ]
    ):
        amb = tmp_path / f"amb-{idx}.md"
        amb.write_text(
            local_plan.read_text(encoding="utf-8").replace(
                "Hub 本机、隔离候选副本、新会话和仓外测试对象。使用受控环境证据验证 PPE 判定，禁止发布、合并、真实发信或变更共享泳道。",
                env_text,
            ),
            encoding="utf-8",
        )
        code_amb, res_amb = _run_gate("lock", str(amb))
        assert code_amb == 2 and res_amb["outcome"] == "unverified", (env_text, code_amb, res_amb)


def test_multi_surface_item_negative_example_filtering_and_combined_readbacks(tmp_path: Path):
    """R2 Defect (2): one item requires UI AND DB; API negative example ignored; HTTP/DOM/DB-only stay unverified."""
    plan = tmp_path / "multi-surface-plan.md"
    plan.write_text(
        """# 验收清单

## 必须通过
1. 提供版本不匹配的 PPE 检查结果，即使 HTTP 200 也应得到未验证。
2. 要求独立核验 UI 和 DB，只提供 API 成功证据时应记未验证；在正确版本观察到错误结果应记失败。

## 观察项
- 记录正向与反例输出。

## 相邻回归
- 保留权限边界。

## 环境与方法
Hub 本机、隔离候选副本和仓外测试对象，禁止变更共享泳道。

## 本期不测
- 共享库上线另按已有权限决定。
""",
        encoding="utf-8",
    )
    code_l, locked = _run_gate("lock", str(plan))
    assert code_l == 0
    assert locked["required_surfaces"] == {"1": [], "2": ["data", "ui"]}

    sha = "54c55441533e"
    handoff_path = tmp_path / "handoff.json"
    handoff_path.write_text(
        json.dumps(
            {
                "status": "READY_FOR_VERIFICATION",
                "requirement": "Multi-surface UI + DB verification",
                "plan_path": str(plan),
                "plan_sha256": locked["sha256"],
                "branch": "feat/multi-surface",
                "candidate_sha": sha,
                "acceptance_target": "local",
                "required_surfaces": {"1": ["cli"]},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    code_h, res_h = _run_gate("check-handoff", str(handoff_path), "--expect-sha", sha, "--reviewer-view")
    assert code_h == 0
    assert res_h["reviewer_brief"]["required_surfaces"] == {"1": ["cli"], "2": ["data", "ui"]}

    cli_art = tmp_path / "cli.json"
    cli_art.write_text(
        json.dumps({"command": "doctor --expect-sha", "exit_code": 2, "output": "unverified"}), encoding="utf-8"
    )
    api_art = tmp_path / "api.json"
    api_art.write_text(
        json.dumps({"method": "POST", "path": "/api/items", "status_code": 200, "body": {"ok": True}}),
        encoding="utf-8",
    )
    ui_ok = _write_ui_artifact(tmp_path / "ui_ok.json", "magenta-99")
    ui_bad = _write_ui_artifact(tmp_path / "ui_bad.json", "cobalt-73")
    db_ok = _write_sqlite_db(tmp_path / "db_ok.sqlite", "magenta-99")
    db_bad = _write_sqlite_db(tmp_path / "db_bad.sqlite", "cobalt-73")
    verdict_path = tmp_path / "verdict.json"

    def run_item2(item2_entries: list[dict[str, Any]]) -> tuple[int, dict[str, Any]]:
        verdict_path.write_text(
            json.dumps(
                {
                    "outcome": "passed",
                    "candidate_sha": sha,
                    "plan_sha256": locked["sha256"],
                    "acceptance_target": "local",
                    "independent_evidence_recorded_before_reconcile": True,
                    "independent_evidence_paths": [
                        str(cli_art),
                        str(api_art),
                        str(ui_ok),
                        str(ui_bad),
                        str(db_ok),
                        str(db_bad),
                    ],
                    "items": [
                        {
                            "id": "1",
                            "surface": "cli",
                            "status": "passed",
                            "artifact": str(cli_art),
                            "observed_path": "exit_code",
                            "expected": 2,
                        },
                        *item2_entries,
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))

    # HTTP-only -> exit 2 (unverified, missing data + ui)
    c_http, r_http = run_item2(
        [{"id": "2", "surface": "api", "status": "passed", "artifact": str(api_art), "expected": {"status_code": 200}}]
    )
    assert c_http == 2 and r_http["items"][1]["missing_surfaces"] == ["data", "ui"]

    # DOM-only -> exit 2 (unverified, missing data)
    c_dom, r_dom = run_item2(
        [
            {
                "id": "2",
                "surface": "ui",
                "status": "passed",
                "artifact": str(ui_ok),
                "observed_path": "dom.text",
                "expected": "magenta-99",
            }
        ]
    )
    assert c_dom == 2 and r_dom["items"][1]["missing_surfaces"] == ["data"]

    # DB-only -> exit 2 (unverified, missing ui)
    c_db, r_db = run_item2(
        [
            {
                "id": "2",
                "surface": "data",
                "status": "passed",
                "artifact": str(db_ok),
                "query": "SELECT label FROM items WHERE id = 1",
                "observed_path": "rows.0.label",
                "expected": "magenta-99",
            }
        ]
    )
    assert c_db == 2 and r_db["items"][1]["missing_surfaces"] == ["ui"]

    # Combined UI + DB via nested observations -> exit 0
    c_ok, r_ok = run_item2(
        [
            {
                "id": "2",
                "status": "passed",
                "observations": [
                    {"surface": "ui", "artifact": str(ui_ok), "observed_path": "dom.text", "expected": "magenta-99"},
                    {
                        "surface": "data",
                        "artifact": str(db_ok),
                        "query": "SELECT label FROM items WHERE id = 1",
                        "observed_path": "rows.0.label",
                        "expected": "magenta-99",
                    },
                ],
            }
        ]
    )
    assert c_ok == 0 and r_ok["evidence_coverage"] == "2/2" and r_ok["items"][1]["observed_surfaces"] == ["data", "ui"]

    # Combined UI + DB via two entries sharing id="2" -> exit 0
    c_split, r_split = run_item2(
        [
            {
                "id": "2",
                "surface": "ui",
                "status": "passed",
                "artifact": str(ui_ok),
                "observed_path": "dom.text",
                "expected": "magenta-99",
            },
            {
                "id": "2",
                "surface": "data",
                "status": "passed",
                "artifact": str(db_ok),
                "query": "SELECT label FROM items WHERE id = 1",
                "observed_path": "rows.0.label",
                "expected": "magenta-99",
            },
        ]
    )
    assert c_split == 0 and r_split["evidence_coverage"] == "2/2"

    # Combined with real mismatch on DB (or UI) -> exit 1 (failed)
    c_fail_db, r_fail_db = run_item2(
        [
            {
                "id": "2",
                "status": "passed",
                "observations": [
                    {"surface": "ui", "artifact": str(ui_ok), "observed_path": "dom.text", "expected": "magenta-99"},
                    {
                        "surface": "data",
                        "artifact": str(db_bad),
                        "query": "SELECT label FROM items WHERE id = 1",
                        "observed_path": "rows.0.label",
                        "expected": "magenta-99",
                    },
                ],
            }
        ]
    )
    assert c_fail_db == 1 and r_fail_db["failed_ids"] == ["2"]

    c_fail_ui, r_fail_ui = run_item2(
        [
            {
                "id": "2",
                "status": "passed",
                "observations": [
                    {"surface": "ui", "artifact": str(ui_bad), "observed_path": "dom.text", "expected": "magenta-99"},
                    {
                        "surface": "data",
                        "artifact": str(db_ok),
                        "query": "SELECT label FROM items WHERE id = 1",
                        "observed_path": "rows.0.label",
                        "expected": "magenta-99",
                    },
                ],
            }
        ]
    )
    assert c_fail_ui == 1 and r_fail_ui["failed_ids"] == ["2"]


def test_production_only_exact_equality_no_substring_collapse(tmp_path: Path):
    """R2 Defect (3): 'Orchid request count' and 'Orchid request count by region' stay strictly separate."""
    plan = _write_plan(
        tmp_path / "acceptance-plan.md",
        hard_heading="## 必须通过",
        hard_gates="1. CLI 命令行入口退出码 0\n",
        out_of_scope=(
            "- Orchid request count（仅生产可证，交 robin-release）\n"
            "- Orchid request count by region（仅生产可证，交 robin-release）\n"
        ),
    )
    _, locked = _run_gate("lock", str(plan))
    sha = "a1b2c3d4e5f6"
    cli_art = tmp_path / "cli.json"
    cli_art.write_text(json.dumps({"command": "run", "exit_code": 0, "output": "ok"}), encoding="utf-8")

    # Even when plan has one and handoff has the other (or both), neither collapses into the other
    handoff_path = tmp_path / "handoff.json"
    handoff_path.write_text(
        json.dumps(
            {
                "status": "READY_FOR_VERIFICATION",
                "requirement": "Orchid metrics separation",
                "plan_path": str(plan),
                "plan_sha256": locked["sha256"],
                "branch": "feat/orchid",
                "candidate_sha": sha,
                "acceptance_target": "local",
                "production_only_items": ["Orchid request count", "Orchid request count by region"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    code_h, res_h = _run_gate("check-handoff", str(handoff_path), "--expect-sha", sha, "--reviewer-view")
    assert code_h == 0
    assert res_h["reviewer_brief"]["production_only_items"] == [
        "Orchid request count",
        "Orchid request count by region",
    ]

    verdict_path = tmp_path / "verdict.json"

    def run_prod(items: list[Any]) -> tuple[int, dict[str, Any]]:
        verdict_path.write_text(
            json.dumps(
                {
                    "outcome": "passed",
                    "candidate_sha": sha,
                    "plan_sha256": locked["sha256"],
                    "acceptance_target": "local",
                    "independent_evidence_recorded_before_reconcile": True,
                    "independent_evidence_paths": [str(cli_art)],
                    "items": [
                        {
                            "id": "1",
                            "surface": "cli",
                            "status": "passed",
                            "artifact": str(cli_art),
                            "observed_path": "exit_code",
                            "expected": 0,
                        }
                    ],
                    "production_only_handoff": {"target_skill": "robin-release", "items": items},
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))

    # Only 'Orchid request count' -> exit 2 missing 'Orchid request count by region'
    c1, r1 = run_prod(["Orchid request count"])
    assert c1 == 2 and r1["missing_production_only_items"] == ["Orchid request count by region"]

    # Only 'Orchid request count by region' -> exit 2 missing 'Orchid request count'
    c2, r2 = run_prod(["Orchid request count by region"])
    assert c2 == 2 and r2["missing_production_only_items"] == ["Orchid request count"]

    # Both exact items -> exit 0
    c3, r3 = run_prod(["Orchid request count", "Orchid request count by region"])
    assert c3 == 0 and r3["release_handoff_outcome"] == "passed" and r3["missing_production_only_items"] == []

    # ID-keyed items also enforce exact ID and text equality
    handoff_id = tmp_path / "handoff_id.json"
    handoff_id.write_text(
        json.dumps(
            {
                "status": "READY_FOR_VERIFICATION",
                "requirement": "Orchid ID-keyed separation",
                "plan_path": str(plan),
                "plan_sha256": locked["sha256"],
                "branch": "feat/orchid",
                "candidate_sha": sha,
                "acceptance_target": "local",
                "production_only_items": [
                    {"id": "P1", "item": "Orchid request count"},
                    {"id": "P2", "item": "Orchid request count by region"},
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    verdict_path.write_text(
        json.dumps(
            {
                "outcome": "passed",
                "candidate_sha": sha,
                "plan_sha256": locked["sha256"],
                "acceptance_target": "local",
                "independent_evidence_recorded_before_reconcile": True,
                "independent_evidence_paths": [str(cli_art)],
                "items": [
                    {
                        "id": "1",
                        "surface": "cli",
                        "status": "passed",
                        "artifact": str(cli_art),
                        "observed_path": "exit_code",
                        "expected": 0,
                    }
                ],
                "production_only_handoff": {
                    "target_skill": "robin-release",
                    "items": [{"id": "P1", "item": "Orchid request count"}],
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    c4, r4 = _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_id))
    assert c4 == 2 and r4["missing_production_only_items"] == [{"id": "P2", "item": "Orchid request count by region"}]


def test_english_api_insufficient_negative_example_and_explicit_api_ui_db_controls(tmp_path: Path):
    """R3 regression: 'API success alone is insufficient' stays UI+DB; explicit API+UI+DB still requires all three."""
    plan = tmp_path / "english-plan.md"
    plan.write_text(
        """# Acceptance Plan

## Hard Gates
1. Verify UI and DB independently. API success alone is insufficient.
2. Verify API response, UI rendering, and DB persistence independently.
3. Verify badge state [surfaces: ui, db]. An HTTP 200 response from the API does not cover this check.

## Environment
Run locally on host. Do not deploy to PPE lane.

## Out of Scope
- None
""",
        encoding="utf-8",
    )
    code_l, locked = _run_gate("lock", str(plan))
    assert code_l == 0
    assert locked["ppe_required"] is False
    assert locked["required_surfaces"] == {
        "1": ["data", "ui"],
        "2": ["api", "data", "ui"],
        "3": ["data", "ui"],
    }

    sha = "6e433e002551"
    handoff_path = tmp_path / "handoff.json"
    handoff_path.write_text(
        json.dumps(
            {
                "status": "READY_FOR_VERIFICATION",
                "requirement": "English UI+DB negative substitute vs explicit API+UI+DB",
                "plan_path": str(plan),
                "plan_sha256": locked["sha256"],
                "branch": "feat/english-surfaces",
                "candidate_sha": sha,
                "acceptance_target": "local",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    code_h, res_h = _run_gate("check-handoff", str(handoff_path), "--expect-sha", sha, "--reviewer-view")
    assert code_h == 0
    assert res_h["reviewer_brief"]["required_surfaces"] == locked["required_surfaces"]

    ui_ok = _write_ui_artifact(tmp_path / "ui_ok.json", "magenta-99")
    db_ok = _write_sqlite_db(tmp_path / "db_ok.sqlite", "magenta-99")
    api_ok = tmp_path / "api_ok.json"
    api_ok.write_text(
        json.dumps({"method": "POST", "path": "/api/items", "status_code": 200, "body": {"label": "magenta-99"}}),
        encoding="utf-8",
    )
    api_bad = tmp_path / "api_bad.json"
    api_bad.write_text(
        json.dumps({"method": "POST", "path": "/api/items", "status_code": 500, "body": {"error": "boom"}}),
        encoding="utf-8",
    )

    ui_obs = {"surface": "ui", "artifact": str(ui_ok), "observed_path": "dom.text", "expected": "magenta-99"}
    db_obs = {
        "surface": "data",
        "artifact": str(db_ok),
        "query": "SELECT label FROM items WHERE id = 1",
        "observed_path": "rows.0.label",
        "expected": "magenta-99",
    }
    api_obs = {
        "surface": "api",
        "artifact": str(api_ok),
        "expected": {"status_code": 200, "body": {"label": "magenta-99"}},
    }
    api_bad_obs = {"surface": "api", "artifact": str(api_bad), "expected": {"status_code": 200}}
    verdict_path = tmp_path / "verdict.json"

    def run_items(item1: dict[str, Any], item2: dict[str, Any], item3: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        verdict_path.write_text(
            json.dumps(
                {
                    "outcome": "passed",
                    "candidate_sha": sha,
                    "plan_sha256": locked["sha256"],
                    "acceptance_target": "local",
                    "independent_evidence_recorded_before_reconcile": True,
                    "independent_evidence_paths": [str(ui_ok), str(db_ok), str(api_ok), str(api_bad)],
                    "items": [item1, item2, item3],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return _run_gate("check-verdict", str(verdict_path), "--handoff", str(handoff_path))

    good1 = {"id": "1", "status": "passed", "observations": [ui_obs, db_obs]}
    good2 = {"id": "2", "status": "passed", "observations": [api_obs, ui_obs, db_obs]}
    good3 = {"id": "3", "status": "passed", "observations": [ui_obs, db_obs]}

    # Positive control: item 1 (UI+DB with 'API success alone is insufficient'), item 2 (API+UI+DB), item 3 (pinned UI+DB) -> exit 0
    c_all, r_all = run_items(good1, good2, good3)
    assert c_all == 0 and r_all["evidence_coverage"] == "3/3"

    # Negative on item 1: HTTP-only stays unverified (exit 2)
    c_http1, r_http1 = run_items({"id": "1", "status": "passed", "observations": [api_obs]}, good2, good3)
    assert c_http1 == 2 and r_http1["items"][0]["missing_surfaces"] == ["data", "ui"]

    # Control on item 2 (explicit API+UI+DB): UI+DB without API -> incomplete -> exit 2 (missing api)
    c_no_api, r_no_api = run_items(good1, {"id": "2", "status": "passed", "observations": [ui_obs, db_obs]}, good3)
    assert c_no_api == 2 and r_no_api["items"][1]["missing_surfaces"] == ["api"]

    # Control on item 2 (explicit API+UI+DB): API+UI without DB -> incomplete -> exit 2 (missing data)
    c_no_db, r_no_db = run_items(good1, {"id": "2", "status": "passed", "observations": [api_obs, ui_obs]}, good3)
    assert c_no_db == 2 and r_no_db["items"][1]["missing_surfaces"] == ["data"]

    # Control on item 2 (explicit API+UI+DB): real API mismatch -> exit 1 (failed)
    c_fail_api, r_fail_api = run_items(
        good1, {"id": "2", "status": "passed", "observations": [api_bad_obs, ui_obs, db_obs]}, good3
    )
    assert c_fail_api == 1 and r_fail_api["failed_ids"] == ["2"]
