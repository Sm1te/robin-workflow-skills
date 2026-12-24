#!/usr/bin/env python3
"""Executable acceptance handoff gate for Robin's canonical skills.

Enforces the off-repo acceptance contract across robin-blueprint, robin-implement,
robin-acceptance, a project verification CLI, and robin-release:
  - lock: validate and SHA-256-lock an off-repo numbered acceptance-plan.md
  - verify-plan: verify locked plan location, structure, environment/PPE decision,
    and SHA-256
  - check-handoff: verify READY_FOR_VERIFICATION, fixed/pushed candidate SHA,
    pre-production doctor --expect-sha exit 0 (when required) or local acceptance,
    stale-SHA invalidation, required surfaces per check, and optional Phase-1
    reviewer-isolated view
  - check-verdict: verify exact checklist digest (plan_sha256) and candidate SHA
    binding, independent evidence isolation before reconciliation, per-surface
    structured evidence validated directly from actual artifact contents
    (supporting multi-surface checks, expected vs observed, no reliance on
    labels/path names/self-declared pass), and exact production-only release
    handoff completeness (separate from feature correctness and release
    observations)

"PPE" below means any staging / pre-production environment. acceptance_target accepts
`local` or one of `staging`, `preview`, `preprod`, `ppe`; plan wording may use any of them.

Exit codes (a project verification CLI should use the same values):
  0 = passed / valid
  1 = failed (observed behavior mismatch)
  2 = unverified (wrong SHA/digest/env, missing/unusable evidence, missing
      required surface, isolation or release-handoff gap)
  3 = usage or contract error (in-repo path, invalid schema, protected branch target)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any, NoReturn

EXIT_PASSED = 0
EXIT_FAILED = 1
EXIT_UNVERIFIED = 2
EXIT_USAGE = 3

PROTECTED_BRANCHES = frozenset({"main", "master"})
ALLOWED_ITEM_STATUSES = frozenset({"passed", "failed", "unverified", "not_applicable"})
PREPROD_TARGETS = ("ppe", "staging", "preview", "preprod")
_PREPROD = rf"(?:{'|'.join(PREPROD_TARGETS)})"
HTTP_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"})
SQLITE_HEADER = b"SQLite format 3\x00"
OPERATOR_KEYS = frozenset({"eq", "ne", "contains", "in", "gte", "lte", "regex"})

SURFACE_ALIASES: dict[str, str] = {
    "ui": "ui",
    "browser": "ui",
    "dom": "ui",
    "web": "ui",
    "data": "data",
    "db": "data",
    "database": "data",
    "sqlite": "data",
    "storage": "data",
    "api": "api",
    "http": "api",
    "rpc": "api",
    "auth": "auth",
    "permission": "auth",
    "permissions": "auth",
    "rbac": "auth",
    "defaults": "defaults",
    "config": "defaults",
    "configuration": "defaults",
    "cli": "cli",
    "prompt": "cli",
    "skill": "cli",
}

EXECUTOR_PRIVATE_FIELDS = (
    "executor_scripts",
    "executor_evidence",
    "executor_notes",
    "scenario_impl",
    "checks_run",
    "artifacts",
)

_HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_ITEM_RE = re.compile(r"^\s*(?:[-*]\s+)?(\d+(?:\.\d+)?|[A-Za-z]\d+)[.)、:]\s+(.+?)\s*$")
_BULLET_PREFIX_RE = re.compile(r"^\s*(?:[-*•]\s+|(?:\d+(?:\.\d+)?|[A-Za-z]\d+)[.)、:]\s+)")
_UNRESOLVED_RE = re.compile(r"(?:\bTBD\b|\bTODO\b|待定|\?\?\?)", re.IGNORECASE)
_PPE_YES_RE = re.compile(r"(?:^|[\s：:（(「【])(是|需要|yes|true)(?:$|[\s，,。；;）)」】])", re.IGNORECASE)
_PPE_NO_RE = re.compile(
    r"(?:^|[\s：:（(「【])(否|不需要|不上|无需|no|false|仅本地|local(?:ly)?)(?:$|[\s，,。；;）)」】])", re.IGNORECASE
)
_ENV_AMBIGUOUS_RE = re.compile(
    rf"(?:\bTBD\b|\bTODO\b|待定|视情况|本地或\s*{_PREPROD}|{_PREPROD}\s*或\s*本地|local\s+or\s+{_PREPROD}|{_PREPROD}\s+or\s+local)",
    re.IGNORECASE,
)
_ENV_LOCAL_RE = re.compile(rf"(?:本机|本地|仅本地|\blocal(?:ly)?\b|(?:不上|无需|不部署)\s*{_PREPROD})", re.IGNORECASE)
_ENV_PPE_REQ_RE = re.compile(
    rf"(?:部署(?:到|至)?\s*{_PREPROD}|上\s*{_PREPROD}\s*(?:泳道|环境)|在\s*{_PREPROD}\s*(?:泳道|环境)(?:实测|验收|执行|运行)|目标(?:泳道|环境)\s*[:：]?\s*{_PREPROD}"
    rf"|ppe_[a-z0-9_]+|\brequire[sd]?\s+{_PREPROD}\b|\bdeploy(?:ed)?\s+to\s+{_PREPROD}\b|\bon\s+{_PREPROD}\s+(?:lane|environment)\b)",
    re.IGNORECASE,
)
# A bare "PPE" heading is enough; the other names are ordinary words, so they need a decision phrase.
_PPE_HEADING_RE = re.compile(rf"(?:\bppe\b|(?:上不上|是否(?:需要|上)?)\s*{_PREPROD})", re.IGNORECASE)
_ENV_NEGATED_CLAUSE_RE = re.compile(r"(?:禁止|不需要|无需|免上|不上|不部署|不跑|不碰|do\s+not|forbid)", re.IGNORECASE)

_PROD_ONLY_CUE_RE = re.compile(
    r"(?:仅生产可证|production[- ]only|robin-release|线上灰度|生产流量|生产指标|灰度放量)", re.IGNORECASE
)
_PROD_NOTE_SUFFIX_RE = re.compile(
    r"\s*[（(][^）)]*(?:仅生产可证|production[- ]only|robin-release)[^）)]*[）)]\s*$", re.IGNORECASE
)

_CLAUSE_SPLIT_RE = re.compile(r"(?:[。；;，,→｜|\n]+|\.(?:\s+|$))")
_NEGATIVE_CLAUSE_RE = re.compile(
    r"(?:坏实现|只提供|仅提供|只看|仅看|只给|仅给|不能替代|不能仅|不应|不得|不算|不足以|不够|即使|"
    r"应记未验证|记未验证|判未验证|应得到未验证|得到未验证|应记失败|记失败|判失败|不测|不依赖|"
    r"bad\s+impl|negative\s+example|only\s+provid|provid\w*\s+only|not\s+sufficient|\binsufficient\b|"
    r"\bnot\s+enough\b|\bdoes\s+not\s+(?:prove|suffice|replace)\b|cannot\s+replace|"
    r"must\s+stay\s+unverified|should\s+be\s+unverified|even\s+if|\balone\b.*\b(?:not|unverified|insufficient|fail))",
    re.IGNORECASE,
)
_INLINE_SURFACE_PIN_RE = re.compile(
    r"(?:\[\s*surfaces?\s*:\s*([^\]]+)\]|（\s*行为面\s*[:：]\s*([^）]+)）)", re.IGNORECASE
)

_SURFACE_CUES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ui", re.compile(r"(?:chromium|playwright|\bdom\b|浏览器|页面渲染|截图|\bui\b|视口|焦点)", re.IGNORECASE)),
    (
        "data",
        re.compile(r"(?:sqlite|mysql|postgres|\bdb\b|数据库|数据表|落盘|读库|表字段|核账|持久化)", re.IGNORECASE),
    ),
    ("auth", re.compile(r"(?:未授权|越权|权限隔离|unauthenticated|unauthorized|\b403\b|\b401\b)", re.IGNORECASE)),
    ("defaults", re.compile(r"(?:默认值|配置中心|动态开关|feature\s+flag|配置生效|target\s+process|\bdefaults\b)", re.IGNORECASE)),
    ("cli", re.compile(r"(?:quick_validate|handoff_gate|\bcli\b|命令行|退出码|\bpytest\b)", re.IGNORECASE)),
    ("api", re.compile(r"(?:\bhttp\b|\bapi\b|\brpc\b|接口返回)", re.IGNORECASE)),
)
_SQL_READONLY_RE = re.compile(r"^\s*(?:SELECT|WITH)\b", re.IGNORECASE)
_SQL_FORBIDDEN_RE = re.compile(
    r"\b(?:INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|DETACH|PRAGMA|VACUUM)\b", re.IGNORECASE
)


class GateError(Exception):
    def __init__(self, code: int, outcome: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.outcome = outcome
        self.message = message
        self.details = details or {}


class _Parser(argparse.ArgumentParser):
    """Map CLI argument errors to exit code 3 so they are never confused with exit 2 (unverified)."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        _emit({"outcome": "usage_error", "exit_code": EXIT_USAGE, "error": message})
        sys.exit(EXIT_USAGE)


def _emit(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _resolve_path(raw: str | Path) -> Path:
    return Path(raw).expanduser().resolve()


def _is_git_root(folder: Path) -> bool:
    marker = folder / ".git"
    if marker.is_dir():
        return (marker / "HEAD").is_file()
    if marker.is_file():
        try:
            return marker.read_text(encoding="utf-8", errors="ignore").lstrip().startswith("gitdir:")
        except OSError:
            return False
    return False


def _is_inside_git_repo(path: Path) -> bool:
    cur = path if path.is_dir() else path.parent
    for folder in (cur, *cur.parents):
        if _is_git_root(folder):
            return True
    return False


def _ensure_off_repo(path: Path, label: str) -> Path:
    resolved = _resolve_path(path)
    if _is_inside_git_repo(resolved):
        raise GateError(
            EXIT_USAGE,
            "usage_error",
            f"{label} must be stored outside any Git repository: {resolved}",
        )
    return resolved


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sha_matches(actual: str, expected: str) -> bool:
    a = actual.strip().lower()
    e = expected.strip().lower()
    if not (_HEX_SHA_RE.fullmatch(a) and _HEX_SHA_RE.fullmatch(e)):
        return False
    return a.startswith(e) or e.startswith(a)


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _normalize_surface(raw: str) -> str:
    return SURFACE_ALIASES.get(raw.strip().lower(), "")


def _infer_plan_surfaces(text: str) -> list[str]:
    """Use explicit inline surface pins when present; otherwise derive from positive clauses, skipping negative substitutes."""
    pinned: set[str] = set()
    for match in _INLINE_SURFACE_PIN_RE.finditer(text):
        raw_list = match.group(1) or match.group(2) or ""
        for tok in re.split(r"[,，+/&\s]+", raw_list.strip()):
            norm = _normalize_surface(tok)
            if norm:
                pinned.add(norm)
    if pinned:
        return sorted(pinned)
    found: set[str] = set()
    for clause in _CLAUSE_SPLIT_RE.split(text):
        chunk = clause.strip()
        if not chunk or _NEGATIVE_CLAUSE_RE.search(chunk):
            continue
        for surface, pattern in _SURFACE_CUES:
            if pattern.search(chunk):
                found.add(surface)
    return sorted(found)


def _norm_text(text: str) -> str:
    cleaned = _PROD_NOTE_SUFFIX_RE.sub("", text.strip()).replace("`", "")
    return re.sub(r"\s+", " ", cleaned).strip().lower()


def _classify_section(line: str) -> str | None:
    stripped = line.strip()
    is_heading = stripped.startswith("#") or re.match(r"^\d+[.)、]\s*\*\*", stripped) is not None
    if not is_heading:
        return None
    low = stripped.lower()
    if any(tok in stripped for tok in ("硬门槛", "必须通过", "必过项")) or "hard gate" in low or "must pass" in low:
        return "hard_gates"
    if "观察项" in stripped or "observation" in low:
        return "observations"
    if any(tok in stripped for tok in ("老功能回归", "相邻回归", "回归")) or "regression" in low:
        return "regression"
    if _PPE_HEADING_RE.search(low):
        return "ppe"
    if any(tok in stripped for tok in ("环境与方法", "验证环境", "测试环境", "执行环境")) or "environment" in low:
        return "env"
    if any(tok in stripped for tok in ("仅生产可证", "生产观察", "上线灰度")) or "production-only" in low:
        return "production_only"
    if "本期不测" in stripped or "out of scope" in low:
        return "out_of_scope"
    if stripped.startswith("#"):
        return "other"
    return None


def _parse_environment_decision(ppe_lines: list[str], env_lines: list[str]) -> bool:
    ppe_text = "\n".join(ppe_lines).strip()
    if ppe_text:
        if _ENV_AMBIGUOUS_RE.search(ppe_text):
            raise GateError(
                EXIT_UNVERIFIED,
                "unverified",
                "Ambiguous PPE decision under 上不上 PPE",
                {"ppe_section": ppe_text[:200]},
            )
        has_yes = bool(_PPE_YES_RE.search(ppe_text))
        has_no = bool(_PPE_NO_RE.search(ppe_text))
        if has_yes == has_no:
            raise GateError(
                EXIT_UNVERIFIED,
                "unverified",
                "Acceptance plan must state a single unambiguous PPE decision (是/否 or yes/no) under 上不上 PPE",
                {"ppe_section": ppe_text[:200]},
            )
        return has_yes

    env_text = "\n".join(env_lines).strip()
    if not env_text:
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            "Acceptance plan missing environment/PPE decision under 上不上 PPE or 环境与方法",
        )
    if _ENV_AMBIGUOUS_RE.search(env_text):
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            "Ambiguous acceptance environment under 环境与方法",
            {"env_section": env_text[:200]},
        )

    has_local = False
    has_ppe_req = False
    for clause in _CLAUSE_SPLIT_RE.split(env_text):
        chunk = clause.strip()
        if not chunk:
            continue
        if _ENV_LOCAL_RE.search(chunk):
            has_local = True
        if _ENV_PPE_REQ_RE.search(chunk) and not _ENV_NEGATED_CLAUSE_RE.search(chunk):
            has_ppe_req = True

    if has_local and not has_ppe_req:
        return False
    if has_ppe_req and not has_local:
        return True
    raise GateError(
        EXIT_UNVERIFIED,
        "unverified",
        "Ambiguous acceptance environment under 环境与方法: state explicit local or PPE execution",
        {"env_section": env_text[:200]},
    )


def _extract_plan_production_only_items(out_of_scope_lines: list[str], prod_section_lines: list[str]) -> list[str]:
    items: list[str] = []
    for raw in prod_section_lines:
        stripped = raw.strip()
        if not stripped:
            continue
        cleaned = _BULLET_PREFIX_RE.sub("", stripped).strip()
        if cleaned:
            items.append(cleaned)
    for raw in out_of_scope_lines:
        stripped = raw.strip()
        if not stripped or not _PROD_ONLY_CUE_RE.search(stripped):
            continue
        cleaned = _BULLET_PREFIX_RE.sub("", stripped).strip()
        if cleaned:
            items.append(cleaned)
    return items


def parse_plan(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise GateError(EXIT_UNVERIFIED, "unverified", f"Locked acceptance plan missing: {path}")
    text = path.read_text(encoding="utf-8")
    sections: dict[str, list[str]] = {
        "hard_gates": [],
        "observations": [],
        "regression": [],
        "ppe": [],
        "env": [],
        "out_of_scope": [],
        "production_only": [],
    }
    current: str | None = None
    for line in text.splitlines():
        found = _classify_section(line)
        if found is not None:
            current = found if found in sections else None
            if current == "ppe":
                remainder = re.sub(rf"^.*?{_PREPROD}\**\s*", "", line, flags=re.IGNORECASE).strip()
                if remainder:
                    sections["ppe"].append(remainder)
            elif current == "env":
                remainder = re.sub(
                    r"^.*?(?:环境与方法|验证环境|测试环境|执行环境|Environment)\**\s*", "", line, flags=re.IGNORECASE
                ).strip()
                if remainder:
                    sections["env"].append(remainder)
            continue
        if current is not None:
            sections[current].append(line)

    hard_gates: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    duplicate_ids: list[str] = []
    unresolved: list[str] = []
    for line in sections["hard_gates"]:
        match = _ITEM_RE.match(line)
        if not match:
            continue
        item_id, body = match.group(1), match.group(2)
        if item_id in seen_ids:
            duplicate_ids.append(item_id)
        seen_ids.add(item_id)
        surfaces = _infer_plan_surfaces(body)
        hard_gates.append({"id": item_id, "text": body, "required_surfaces": surfaces})
        if _UNRESOLVED_RE.search(body):
            unresolved.append(item_id)

    if not hard_gates:
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            "Acceptance plan has no numbered hard-gate items under 硬门槛 / 必须通过 / Hard Gates",
        )
    if duplicate_ids:
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Acceptance plan has duplicate hard-gate IDs: {duplicate_ids}",
            {"duplicate_ids": duplicate_ids},
        )
    if unresolved:
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Hard-gate items still contain unresolved placeholders (待定/TBD/TODO): {unresolved}",
            {"unresolved_ids": unresolved},
        )

    ppe_required = _parse_environment_decision(sections["ppe"], sections["env"])
    prod_only_items = _extract_plan_production_only_items(sections["out_of_scope"], sections["production_only"])

    return {
        "plan_path": str(path),
        "hard_gate_ids": [item["id"] for item in hard_gates],
        "hard_gates": hard_gates,
        "required_surfaces": {item["id"]: item["required_surfaces"] for item in hard_gates},
        "ppe_required": ppe_required,
        "plan_production_only_items": prod_only_items,
    }


def _read_expected_sha256(plan_path: Path, sha256_arg: str, sha256_file: Path | None) -> str:
    if sha256_arg:
        value = sha256_arg.strip().lower()
        if not _SHA256_RE.fullmatch(value):
            raise GateError(EXIT_USAGE, "usage_error", f"Invalid --sha256 hex digest: {sha256_arg}")
        return value
    hash_path = _ensure_off_repo(sha256_file or plan_path.with_name("acceptance-plan.sha256"), "sha256 file")
    if not hash_path.is_file():
        raise GateError(EXIT_UNVERIFIED, "unverified", f"Locked plan SHA-256 file missing: {hash_path}")
    first_line = next((ln.strip() for ln in hash_path.read_text(encoding="utf-8").splitlines() if ln.strip()), "")
    token = first_line.split()[0].lower() if first_line else ""
    if not _SHA256_RE.fullmatch(token):
        raise GateError(EXIT_UNVERIFIED, "unverified", f"Malformed SHA-256 file: {hash_path}")
    return token


def verify_plan(plan_path: Path, *, expected_sha256: str = "", sha256_file: Path | None = None) -> dict[str, Any]:
    resolved = _ensure_off_repo(plan_path, "acceptance plan")
    parsed = parse_plan(resolved)
    expected = _read_expected_sha256(resolved, expected_sha256, sha256_file)
    actual = _sha256_file(resolved)
    if actual != expected:
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Locked acceptance plan SHA-256 mismatch: expected {expected[:12]}, got {actual[:12]}",
            {"expected_sha256": expected, "actual_sha256": actual, "plan_path": str(resolved)},
        )
    return {
        "outcome": "passed",
        "exit_code": EXIT_PASSED,
        "plan_path": str(resolved),
        "sha256": actual,
        "hard_gate_ids": parsed["hard_gate_ids"],
        "hard_gates": parsed["hard_gates"],
        "required_surfaces": parsed["required_surfaces"],
        "ppe_required": parsed["ppe_required"],
        "plan_production_only_items": parsed["plan_production_only_items"],
    }


def lock_plan(plan_path: Path, *, sha256_out: Path | None = None) -> dict[str, Any]:
    resolved = _ensure_off_repo(plan_path, "acceptance plan")
    parsed = parse_plan(resolved)
    digest = _sha256_file(resolved)
    out_path = _ensure_off_repo(sha256_out or resolved.with_name("acceptance-plan.sha256"), "sha256 output")
    out_path.write_text(f"{digest}  {resolved.name}\n", encoding="utf-8")
    return {
        "outcome": "passed",
        "exit_code": EXIT_PASSED,
        "plan_path": str(resolved),
        "sha256_path": str(out_path),
        "sha256": digest,
        "hard_gate_ids": parsed["hard_gate_ids"],
        "required_surfaces": parsed["required_surfaces"],
        "ppe_required": parsed["ppe_required"],
        "plan_production_only_items": parsed["plan_production_only_items"],
    }


def _load_json(path: Path, label: str) -> dict[str, Any]:
    resolved = _ensure_off_repo(path, label)
    if not resolved.is_file():
        raise GateError(EXIT_UNVERIFIED, "unverified", f"{label} missing: {resolved}")
    try:
        data = json.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise GateError(EXIT_USAGE, "usage_error", f"Invalid JSON in {label} ({resolved}): {e}") from e
    if not isinstance(data, dict):
        raise GateError(EXIT_USAGE, "usage_error", f"{label} must be a JSON object: {resolved}")
    return data


def _git_output(repo: Path, args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def _verify_doctor_result(doctor_path: Path, lane: str, candidate_sha: str) -> dict[str, Any]:
    data = _load_json(doctor_path, "PPE doctor result")
    if data.get("scenario") != "doctor":
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Doctor evidence scenario must be 'doctor', got {data.get('scenario')!r}",
        )
    if data.get("exit_code") != 0 or data.get("outcome") != "passed":
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"PPE doctor did not pass with exit 0: outcome={data.get('outcome')!r} exit_code={data.get('exit_code')!r}",
        )
    if data.get("env") != lane:
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"PPE doctor env mismatch: expected {lane!r}, got {data.get('env')!r}",
        )
    checks = data.get("checks")
    if not isinstance(checks, list):
        raise GateError(EXIT_UNVERIFIED, "unverified", "PPE doctor result missing checks list")
    version_check = next((c for c in checks if isinstance(c, dict) and c.get("name") == "version"), None)
    if not isinstance(version_check, dict) or version_check.get("outcome") != "passed":
        raise GateError(EXIT_UNVERIFIED, "unverified", "PPE doctor missing passed version check")
    vdata = version_check.get("data")
    if not isinstance(vdata, dict):
        raise GateError(EXIT_UNVERIFIED, "unverified", "PPE doctor version check missing data")
    if vdata.get("version_endpoint") != "available":
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"PPE doctor version endpoint not available: {vdata.get('version_endpoint')!r}",
        )
    expect_sha = str(vdata.get("expect_sha") or "")
    if not expect_sha or not _sha_matches(candidate_sha, expect_sha):
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"PPE doctor --expect-sha ({expect_sha!r}) missing or does not match candidate SHA ({candidate_sha})",
        )
    clusters = vdata.get("clusters")
    if not isinstance(clusters, dict) or not clusters:
        git_sha = str(vdata.get("git_sha") or "")
        if not _sha_matches(git_sha, candidate_sha):
            raise GateError(
                EXIT_UNVERIFIED,
                "unverified",
                f"PPE doctor git_sha ({git_sha!r}) does not match candidate SHA ({candidate_sha})",
            )
    else:
        for cluster_name, fields in clusters.items():
            if not isinstance(fields, dict):
                raise GateError(EXIT_UNVERIFIED, "unverified", f"Malformed cluster version data for {cluster_name}")
            c_sha = str(fields.get("git_sha") or "")
            if not _sha_matches(c_sha, candidate_sha):
                raise GateError(
                    EXIT_UNVERIFIED,
                    "unverified",
                    f"PPE doctor cluster {cluster_name} git_sha ({c_sha!r}) != candidate SHA ({candidate_sha})",
                )
            c_env = str(fields.get("env") or "")
            if c_env and c_env != lane:
                raise GateError(
                    EXIT_UNVERIFIED,
                    "unverified",
                    f"PPE doctor cluster {cluster_name} env ({c_env!r}) != lane ({lane!r})",
                )
    return {
        "doctor_result": str(_resolve_path(doctor_path)),
        "env": lane,
        "expect_sha": expect_sha,
        "exit_code": 0,
    }


def _prod_entry_identity(entry: Any) -> tuple[str, str]:
    """Return (explicit_id, exact_normalized_text) for a production-only item. Never uses substring matching."""
    if isinstance(entry, str):
        return "", _norm_text(entry)
    if isinstance(entry, dict):
        item_id = str(entry.get("id") or "").strip()
        text = str(entry.get("item") or entry.get("description") or entry.get("text") or "").strip()
        return item_id, _norm_text(text)
    raise GateError(EXIT_USAGE, "usage_error", f"Production-only item must be a string or object, got {type(entry)}")


def _prod_exact_key(entry: Any) -> tuple[str, str]:
    item_id, norm_text = _prod_entry_identity(entry)
    if item_id:
        return "id", item_id
    return "text", norm_text


def _merge_production_only_items(handoff_items: list[Any], plan_items: list[str]) -> list[Any]:
    """Merge handoff and plan production-only items by exact ID/text equality only (zero substring collapse)."""
    merged: list[Any] = []
    seen_keys: set[tuple[str, str]] = set()
    seen_texts: set[str] = set()
    for raw in handoff_items:
        item_id, norm_text = _prod_entry_identity(raw)
        if not item_id and not norm_text:
            continue
        key = ("id", item_id) if item_id else ("text", norm_text)
        if key in seen_keys:
            continue
        merged.append(raw)
        seen_keys.add(key)
        if norm_text:
            seen_texts.add(norm_text)
    for raw in plan_items:
        text = str(raw).strip()
        norm_text = _norm_text(text)
        if not norm_text:
            continue
        if ("text", norm_text) in seen_keys or norm_text in seen_texts:
            continue
        merged.append(text)
        seen_keys.add(("text", norm_text))
        seen_texts.add(norm_text)
    return merged


def _resolve_required_surfaces(hard_gates: list[dict[str, Any]], handoff_pins: Any) -> dict[str, list[str]]:
    pinned: dict[str, set[str]] = {}
    if handoff_pins is not None:
        if not isinstance(handoff_pins, dict):
            raise GateError(
                EXIT_USAGE, "usage_error", "handoff 'required_surfaces' must be an object mapping id -> list"
            )
        for gate_id, raw_val in handoff_pins.items():
            raw_list = [raw_val] if isinstance(raw_val, str) else raw_val
            if not isinstance(raw_list, list):
                raise GateError(EXIT_USAGE, "usage_error", f"required_surfaces[{gate_id!r}] must be a list of surfaces")
            norm_set: set[str] = set()
            for item in raw_list:
                norm = _normalize_surface(str(item))
                if not norm:
                    raise GateError(
                        EXIT_USAGE, "usage_error", f"Unsupported surface {item!r} in required_surfaces[{gate_id!r}]"
                    )
                norm_set.add(norm)
            pinned[str(gate_id).strip()] = norm_set

    resolved: dict[str, list[str]] = {}
    for gate in hard_gates:
        gid = gate["id"]
        merged = set(gate.get("required_surfaces") or []) | pinned.get(gid, set())
        resolved[gid] = sorted(merged)
    return resolved


def check_handoff(
    handoff_path: Path,
    *,
    repo: Path | None = None,
    expect_sha: str = "",
    remote: str = "",
    reviewer_view: bool = False,
) -> dict[str, Any]:
    handoff = _load_json(handoff_path, "handoff manifest")
    if handoff.get("status") != "READY_FOR_VERIFICATION":
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Handoff status must be READY_FOR_VERIFICATION, got {handoff.get('status')!r}",
        )
    requirement = str(handoff.get("requirement") or "").strip()
    if not requirement:
        raise GateError(EXIT_USAGE, "usage_error", "Handoff missing non-empty 'requirement'")

    candidate_sha = str(handoff.get("candidate_sha") or "").strip()
    if not _HEX_SHA_RE.fullmatch(candidate_sha):
        raise GateError(EXIT_UNVERIFIED, "unverified", f"Handoff missing valid candidate_sha: {candidate_sha!r}")

    if expect_sha and not _sha_matches(candidate_sha, expect_sha):
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Stale handoff: candidate_sha ({candidate_sha}) != expected SHA ({expect_sha}); new SHA invalidates old handoff",
        )

    plan_raw = str(handoff.get("plan_path") or "").strip()
    plan_sha256 = str(handoff.get("plan_sha256") or "").strip()
    if not plan_raw or not plan_sha256:
        raise GateError(EXIT_UNVERIFIED, "unverified", "Handoff missing locked plan_path or plan_sha256")
    plan_info = verify_plan(Path(plan_raw), expected_sha256=plan_sha256)

    branch = str(handoff.get("branch") or "").strip()
    if branch in PROTECTED_BRANCHES:
        raise GateError(EXIT_USAGE, "usage_error", f"Candidate branch cannot be protected branch: {branch}")

    if repo is not None:
        repo_path = _resolve_path(repo)
        rc, head_sha, err = _git_output(repo_path, ["rev-parse", "HEAD"])
        if rc != 0:
            raise GateError(EXIT_USAGE, "usage_error", f"Unable to read git HEAD from {repo_path}: {err}")
        if not _sha_matches(head_sha, candidate_sha):
            raise GateError(
                EXIT_UNVERIFIED,
                "unverified",
                f"Stale handoff: repo HEAD ({head_sha}) != handoff candidate_sha ({candidate_sha}); new SHA invalidates old handoff",
            )
        if remote:
            if not branch:
                raise GateError(EXIT_USAGE, "usage_error", "--remote check requires non-empty 'branch' in handoff")
            ref = f"refs/remotes/{remote}/{branch}"
            rc_ref, remote_sha, _ = _git_output(repo_path, ["rev-parse", "--verify", ref])
            if rc_ref != 0:
                raise GateError(
                    EXIT_UNVERIFIED,
                    "unverified",
                    f"Candidate branch not pushed to {remote}/{branch} (missing {ref})",
                )
            rc_anc, _, _ = _git_output(repo_path, ["merge-base", "--is-ancestor", candidate_sha, remote_sha])
            if rc_anc != 0:
                raise GateError(
                    EXIT_UNVERIFIED,
                    "unverified",
                    f"Candidate SHA {candidate_sha} is not pushed to {remote}/{branch} (remote at {remote_sha[:12]})",
                )

    target = str(handoff.get("acceptance_target") or "").strip().lower()
    is_preprod = target in PREPROD_TARGETS
    if target != "local" and not is_preprod:
        allowed = ", ".join(("local", *PREPROD_TARGETS))
        raise GateError(EXIT_USAGE, "usage_error", f"acceptance_target must be one of {allowed}; got {target!r}")
    if plan_info["ppe_required"] and not is_preprod:
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            "Locked acceptance plan requires PPE, but handoff acceptance_target is 'local'",
        )

    lane = str(handoff.get("lane") or "").strip()
    doctor_verified: dict[str, Any] | None = None
    if is_preprod:
        if not lane:
            raise GateError(EXIT_UNVERIFIED, "unverified", "PPE handoff missing target 'lane'")
        doctor_raw = str(handoff.get("doctor_result") or "").strip()
        if not doctor_raw:
            raise GateError(
                EXIT_UNVERIFIED,
                "unverified",
                "PPE handoff missing doctor_result from `<project>-verify doctor --env <env> --expect-sha <sha> --json`",
            )
        doctor_verified = _verify_doctor_result(Path(doctor_raw), lane, candidate_sha)

    raw_prod = handoff.get("production_only_items") or []
    if not isinstance(raw_prod, list):
        raise GateError(EXIT_USAGE, "usage_error", "production_only_items must be a list")
    production_only_items = _merge_production_only_items(raw_prod, plan_info["plan_production_only_items"])
    required_surfaces = _resolve_required_surfaces(plan_info["hard_gates"], handoff.get("required_surfaces"))

    brief: dict[str, Any] = {
        "requirement": requirement,
        "plan_path": plan_info["plan_path"],
        "plan_sha256": plan_info["sha256"],
        "hard_gate_ids": plan_info["hard_gate_ids"],
        "hard_gates": plan_info["hard_gates"],
        "required_surfaces": required_surfaces,
        "repo": str(handoff.get("repo") or (str(_resolve_path(repo)) if repo else "")),
        "branch": branch,
        "candidate_sha": candidate_sha,
        "acceptance_target": target,
        "lane": lane if is_preprod else "",
        "doctor_verified": doctor_verified,
        "production_only_items": production_only_items,
        "isolation_rule": "Record independent observations and raw evidence before reading executor scripts or evidence.",
    }
    if reviewer_view:
        public_brief = {k: v for k, v in brief.items() if k != "hard_gates"}
        return {
            "outcome": "passed",
            "exit_code": EXIT_PASSED,
            "reviewer_brief": public_brief,
            "stripped_executor_fields": [k for k in EXECUTOR_PRIVATE_FIELDS if k in handoff],
        }
    return {
        "outcome": "passed",
        "exit_code": EXIT_PASSED,
        "handoff_path": str(_resolve_path(handoff_path)),
        "reviewer_brief": brief,
    }


def _collect_executor_paths(handoff: dict[str, Any]) -> set[Path]:
    paths: set[Path] = set()
    for key in ("executor_scripts", "executor_evidence", "scenario_impl"):
        value = handoff.get(key)
        if isinstance(value, str) and value.strip():
            paths.add(_resolve_path(value))
        elif isinstance(value, list):
            for entry in value:
                if isinstance(entry, str) and entry.strip():
                    paths.add(_resolve_path(entry))
    return paths


def _overlaps_executor(path: Path, executor_paths: set[Path]) -> bool:
    return any(path == ex or ex in path.parents or path in ex.parents for ex in executor_paths)


def _is_valid_image_file(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        head = path.read_bytes()[:12]
    except OSError:
        return False
    if head.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        return True
    return len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP"


def _read_sqlite_artifact(path: Path, query: str) -> tuple[dict[str, Any] | None, str]:
    q = query.strip()
    if not q or ";" in q.rstrip(";") or not _SQL_READONLY_RE.match(q) or _SQL_FORBIDDEN_RE.search(q):
        return None, "SQLite artifact requires a single read-only SELECT/WITH query"
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            rows = [dict(row) for row in conn.execute(q).fetchall()]
        finally:
            conn.close()
    except sqlite3.Error as e:
        return None, f"SQLite readback failed: {e}"
    return {"engine": "sqlite", "query": q, "rows": rows}, ""


def _has_dom_observation(obj: Any) -> bool:
    if not isinstance(obj, dict):
        return False
    selector = obj.get("selector")
    if not isinstance(selector, str) or not selector.strip():
        return False
    return any(k in obj for k in ("text", "value", "visible", "attributes", "html", "count", "computed_style"))


def _validate_surface_payload(surface: str, payload: dict[str, Any]) -> str:
    """Validate surface-appropriate structure directly from actual artifact content (never labels or filenames)."""
    if surface == "ui":
        url = payload.get("url")
        if not isinstance(url, str) or not url.startswith(("http://", "https://", "file://")):
            return "UI artifact missing real browser 'url' (http/https/file)"
        dom = payload.get("dom")
        elements = payload.get("elements")
        has_dom = _has_dom_observation(dom)
        has_elements = (
            isinstance(elements, list) and bool(elements) and all(_has_dom_observation(el) for el in elements)
        )
        if not (has_dom or has_elements):
            return "UI artifact missing real DOM readback ('dom' or 'elements' with selector + observed field)"
        shot = payload.get("screenshot")
        if isinstance(shot, str) and shot.strip():
            shot_path = _resolve_path(shot)
            if _is_inside_git_repo(shot_path) or not _is_valid_image_file(shot_path):
                return f"UI artifact screenshot is missing, in-repo, or not a valid PNG/JPEG/WEBP image: {shot_path}"
        return ""

    if surface == "data":
        has_store = any(isinstance(payload.get(k), str) and payload[k].strip() for k in ("engine", "store", "database"))
        has_target = any(isinstance(payload.get(k), str) and payload[k].strip() for k in ("query", "table", "key"))
        has_data = (
            isinstance(payload.get("rows"), list)
            or ("before" in payload and "after" in payload)
            or isinstance(payload.get("record"), dict)
        )
        if not (has_store and has_target and has_data):
            return "Data/DB artifact missing required readback fields (engine/store/database + query/table/key + rows/before&after/record)"
        return ""

    if surface == "api":
        method = str(payload.get("method") or "").strip().upper()
        has_target = any(isinstance(payload.get(k), str) and payload[k].strip() for k in ("path", "url"))
        has_status = _is_strict_int(payload.get("status_code"))
        has_body = any(k in payload for k in ("body", "response", "readback"))
        if not (method in HTTP_METHODS and has_target and has_status and has_body):
            return "API artifact missing required HTTP fields (method, path/url, integer status_code, body/response/readback)"
        return ""

    if surface == "auth":
        has_actor = any(isinstance(payload.get(k), str) and payload[k].strip() for k in ("actor", "role"))
        has_http = str(payload.get("method") or "").strip().upper() in HTTP_METHODS and any(
            isinstance(payload.get(k), str) and payload[k].strip() for k in ("path", "url")
        )
        has_cmd = isinstance(payload.get("command"), str) and bool(payload["command"].strip())
        has_code = _is_strict_int(payload.get("status_code")) or _is_strict_int(payload.get("exit_code"))
        if not (has_actor and (has_http or has_cmd) and has_code):
            return "Auth artifact missing server-side rejection fields (actor/role, method+path/command, integer status_code/exit_code)"
        return ""

    if surface == "defaults":
        has_runtime = any(
            isinstance(payload.get(k), str) and payload[k].strip() for k in ("target_process", "runtime", "env")
        )
        has_key = any(isinstance(payload.get(k), str) and payload[k].strip() for k in ("key", "setting"))
        has_val = "observed" in payload or "value" in payload
        if not (has_runtime and has_key and has_val):
            return "Defaults/config artifact missing runtime verification fields (target_process/runtime/env, key/setting, observed/value)"
        return ""

    if surface == "cli":
        has_entry = any(
            isinstance(payload.get(k), str) and payload[k].strip() for k in ("command", "entry", "prompt", "fixture")
        )
        has_obs = _is_strict_int(payload.get("exit_code")) or any(
            k in payload for k in ("output", "stdout", "observed", "response")
        )
        if not (has_entry and has_obs):
            return "CLI/prompt/skill artifact missing real-entry fields (command/entry/prompt/fixture + exit_code/output/observed)"
        return ""

    return f"Unsupported surface: {surface!r}"


def _extract_by_path(data: Any, dotted_path: str) -> tuple[bool, Any]:
    cur = data
    for segment in dotted_path.split("."):
        if isinstance(cur, dict) and segment in cur:
            cur = cur[segment]
        elif isinstance(cur, list) and segment.isdigit():
            idx = int(segment)
            if 0 <= idx < len(cur):
                cur = cur[idx]
            else:
                return False, None
        else:
            return False, None
    return True, cur


def _default_observed(surface: str, payload: dict[str, Any], expected: Any) -> tuple[bool, Any]:
    if surface == "ui":
        if isinstance(payload.get("dom"), dict):
            return True, payload["dom"]
        if isinstance(payload.get("elements"), list):
            return True, payload["elements"]
        return False, None
    if surface == "data":
        if "rows" in payload:
            rows = payload["rows"]
            if isinstance(expected, dict) and isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict):
                return True, rows[0]
            return True, rows
        if "after" in payload:
            return True, payload["after"]
        if "record" in payload:
            return True, payload["record"]
        return False, None
    if surface == "defaults":
        if "observed" in payload:
            return True, payload["observed"]
        if "value" in payload:
            return True, payload["value"]
        return False, None
    return True, payload


def _eval_operator(op: str, observed: Any, target: Any) -> bool:
    if op == "eq":
        return _matches_expected(observed, target)
    if op == "ne":
        return not _matches_expected(observed, target)
    if op == "contains":
        return isinstance(observed, (str, list, dict)) and target in observed
    if op == "in":
        return isinstance(target, list) and any(_matches_expected(observed, x) for x in target)
    if op == "gte":
        return not isinstance(observed, bool) and isinstance(observed, (int, float)) and observed >= target
    if op == "lte":
        return not isinstance(observed, bool) and isinstance(observed, (int, float)) and observed <= target
    if op == "regex":
        return isinstance(observed, str) and re.search(str(target), observed) is not None
    return False


def _matches_expected(observed: Any, expected: Any) -> bool:
    if isinstance(expected, dict):
        if expected and set(expected.keys()).issubset(OPERATOR_KEYS):
            return all(_eval_operator(op, observed, target) for op, target in expected.items())
        if not isinstance(observed, dict):
            return False
        for key, val in expected.items():
            if key not in observed or not _matches_expected(observed[key], val):
                return False
        return True
    if isinstance(expected, list):
        if not isinstance(observed, list) or len(observed) != len(expected):
            return False
        return all(_matches_expected(o, e) for o, e in zip(observed, expected))
    if isinstance(expected, bool) or isinstance(observed, bool):
        return type(observed) is type(expected) and observed == expected
    return observed == expected


def _load_and_validate_artifact(
    artifact_raw: Any,
    surface: str,
    obs_entry: dict[str, Any],
    *,
    executor_paths: set[Path],
    candidate_sha: str,
    plan_sha256: str,
) -> tuple[Path | None, dict[str, Any] | None, str]:
    if not isinstance(artifact_raw, str) or not artifact_raw.strip():
        return None, None, "missing artifact path"
    try:
        artifact_path = _ensure_off_repo(Path(artifact_raw), "item evidence artifact")
    except GateError as e:
        return None, None, e.message
    if not artifact_path.is_file():
        return None, None, f"artifact file missing on disk: {artifact_path}"
    if _overlaps_executor(artifact_path, executor_paths):
        return None, None, f"reviewer isolation violation: artifact overlaps executor artifact/script: {artifact_path}"

    try:
        header = artifact_path.read_bytes()[:16]
    except OSError as e:
        return None, None, f"cannot read artifact {artifact_path}: {e}"

    if header == SQLITE_HEADER:
        if surface != "data":
            return None, None, f"SQLite database artifact is incompatible with surface {surface!r}"
        payload, err = _read_sqlite_artifact(artifact_path, str(obs_entry.get("query") or ""))
        if err or payload is None:
            return None, None, err
        return artifact_path, payload, ""

    try:
        raw_obj = json.loads(artifact_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        return None, None, f"artifact must be a structured JSON capture or SQLite database ({artifact_path}): {e}"
    if not isinstance(raw_obj, dict):
        return None, None, f"artifact JSON must be an object: {artifact_path}"

    art_sha = str(raw_obj.get("candidate_sha") or "").strip()
    if art_sha and not _sha_matches(art_sha, candidate_sha):
        return None, None, f"artifact candidate_sha ({art_sha}) != handoff candidate_sha ({candidate_sha})"
    art_plan = str(raw_obj.get("plan_sha256") or "").strip().lower()
    if art_plan and art_plan != plan_sha256:
        return None, None, f"artifact plan_sha256 ({art_plan[:12]}) != locked plan_sha256 ({plan_sha256[:12]})"

    err = _validate_surface_payload(surface, raw_obj)
    if err:
        return None, None, err
    return artifact_path, raw_obj, ""


def _evaluate_release_handoff(required_items: list[Any], prod_handoff: Any) -> tuple[str, list[Any]]:
    """Enforce exact ID or exact normalized text match for declared production-only items (no substring collapse)."""
    if prod_handoff is not None:
        if not isinstance(prod_handoff, dict) or prod_handoff.get("target_skill") != "robin-release":
            raise GateError(
                EXIT_USAGE,
                "usage_error",
                "production_only_handoff must be an object with target_skill='robin-release'",
            )
        if not isinstance(prod_handoff.get("items"), list) or not prod_handoff["items"]:
            raise GateError(
                EXIT_USAGE,
                "usage_error",
                "production_only_handoff.items must be a non-empty list",
            )

    if not required_items:
        return ("passed" if prod_handoff is not None else "not_required"), []

    if prod_handoff is None:
        return "unverified", list(required_items)

    provided_by_id: dict[str, str] = {}
    provided_texts: set[str] = set()
    for entry in prod_handoff["items"]:
        pid, ptext = _prod_entry_identity(entry)
        if pid:
            provided_by_id[pid] = ptext
        if ptext:
            provided_texts.add(ptext)

    missing: list[Any] = []
    for req in required_items:
        rid, rtext = _prod_entry_identity(req)
        if rid:
            matched = rid in provided_by_id and (not rtext or not provided_by_id[rid] or provided_by_id[rid] == rtext)
        else:
            matched = bool(rtext) and rtext in provided_texts
        if not matched:
            missing.append(req)
    return ("unverified", missing) if missing else ("passed", [])


def _expand_item_observations(entries: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    """Expand one or more verdict entries for a gate ID into (declared_status, observation_spec) pairs."""
    expanded: list[tuple[str, dict[str, Any]]] = []
    for entry in entries:
        declared_status = str(entry["status"]).strip().lower()
        nested = entry.get("observations") if "observations" in entry else entry.get("readbacks")
        if nested is not None:
            if not isinstance(nested, list) or not nested:
                raise GateError(
                    EXIT_USAGE, "usage_error", f"Item {entry['id']} observations/readbacks must be a non-empty list"
                )
            for sub in nested:
                if not isinstance(sub, dict):
                    raise GateError(
                        EXIT_USAGE, "usage_error", f"Each observation in item {entry['id']} must be an object"
                    )
                sub_status = str(sub.get("status") or declared_status).strip().lower()
                if sub_status not in ALLOWED_ITEM_STATUSES:
                    raise GateError(
                        EXIT_USAGE, "usage_error", f"Item {entry['id']} observation has invalid status: {sub_status!r}"
                    )
                expanded.append((sub_status, sub))
        else:
            expanded.append((declared_status, entry))
    return expanded


def _evaluate_observation(
    obs_status: str,
    obs_spec: dict[str, Any],
    *,
    required_set: set[str],
    artifact_surfaces: dict[Path, set[str]],
    executor_paths: set[Path],
    candidate_sha: str,
    plan_sha256: str,
) -> dict[str, Any]:
    if obs_status == "unverified":
        return {
            "surface": _normalize_surface(str(obs_spec.get("surface") or "")),
            "derived_status": "unverified",
            "reason": str(obs_spec.get("reason") or "marked unverified"),
        }

    surface = _normalize_surface(str(obs_spec.get("surface") or ""))
    if not surface:
        return {
            "surface": "",
            "derived_status": "unverified",
            "reason": "missing or unsupported observation 'surface' (ui/data/api/auth/defaults/cli)",
        }

    if required_set and surface not in required_set:
        return {
            "surface": surface,
            "derived_status": "unverified",
            "reason": f"observation surface {surface!r} is not in required_surfaces {sorted(required_set)}",
        }

    if "expected" not in obs_spec:
        return {
            "surface": surface,
            "derived_status": "unverified",
            "reason": "missing 'expected' value for artifact comparison",
        }

    artifact_raw = obs_spec.get("artifact") or obs_spec.get("evidence")
    artifact_path, payload, err = _load_and_validate_artifact(
        artifact_raw,
        surface,
        obs_spec,
        executor_paths=executor_paths,
        candidate_sha=candidate_sha,
        plan_sha256=plan_sha256,
    )
    if err or artifact_path is None or payload is None:
        return {"surface": surface, "derived_status": "unverified", "reason": err}

    prior_surfaces = artifact_surfaces.setdefault(artifact_path, set())
    if prior_surfaces and surface not in prior_surfaces:
        return {
            "surface": surface,
            "artifact": str(artifact_path),
            "derived_status": "unverified",
            "reason": f"artifact reused across incompatible surfaces {sorted(prior_surfaces | {surface})}",
        }
    prior_surfaces.add(surface)

    expected = obs_spec["expected"]
    observed_path = str(obs_spec.get("observed_path") or "").strip()
    if observed_path:
        found_obs, observed = _extract_by_path(payload, observed_path)
    else:
        found_obs, observed = _default_observed(surface, payload, expected)

    if not found_obs:
        return {
            "surface": surface,
            "artifact": str(artifact_path),
            "derived_status": "unverified",
            "reason": f"observed value missing at path {observed_path!r}",
        }

    matched = _matches_expected(observed, expected)
    if not matched or obs_status == "failed":
        return {
            "surface": surface,
            "artifact": str(artifact_path),
            "expected": expected,
            "observed": observed,
            "derived_status": "failed",
            "reason": "observed artifact value does not match expected"
            if not matched
            else "declared failed with artifact",
        }

    return {
        "surface": surface,
        "artifact": str(artifact_path),
        "expected": expected,
        "observed": observed,
        "derived_status": "passed",
    }


def check_verdict(verdict_path: Path, handoff_path: Path, *, expect_sha: str = "") -> dict[str, Any]:
    handoff_check = check_handoff(handoff_path, expect_sha=expect_sha)
    handoff_raw = _load_json(handoff_path, "handoff manifest")
    verdict = _load_json(verdict_path, "acceptance verdict")
    brief = handoff_check["reviewer_brief"]

    v_sha = str(verdict.get("candidate_sha") or "").strip()
    if not _sha_matches(v_sha, brief["candidate_sha"]):
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Verdict candidate_sha ({v_sha!r}) != handoff candidate_sha ({brief['candidate_sha']})",
        )

    v_plan_sha256 = str(verdict.get("plan_sha256") or "").strip().lower()
    if not _SHA256_RE.fullmatch(v_plan_sha256) or v_plan_sha256 != brief["plan_sha256"]:
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Verdict plan_sha256 ({v_plan_sha256[:12]!r}) missing or != locked checklist digest ({brief['plan_sha256'][:12]})",
        )
    v_plan_path = str(verdict.get("plan_path") or "").strip()
    if v_plan_path and _resolve_path(v_plan_path) != _resolve_path(brief["plan_path"]):
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Verdict plan_path ({v_plan_path}) != locked handoff plan_path ({brief['plan_path']})",
        )

    v_target = str(verdict.get("acceptance_target") or "").strip().lower()
    v_lane = str(verdict.get("lane") or "").strip()
    if v_target != brief["acceptance_target"] or (brief["acceptance_target"] in PREPROD_TARGETS and v_lane != brief["lane"]):
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            f"Verdict environment ({v_target}:{v_lane}) != handoff environment ({brief['acceptance_target']}:{brief['lane']})",
        )

    if verdict.get("independent_evidence_recorded_before_reconcile") is not True:
        raise GateError(
            EXIT_UNVERIFIED,
            "unverified",
            "Reviewer isolation violation: independent_evidence_recorded_before_reconcile must be true",
        )
    ev_paths_raw = verdict.get("independent_evidence_paths")
    if not isinstance(ev_paths_raw, list) or not ev_paths_raw:
        raise GateError(EXIT_UNVERIFIED, "unverified", "Missing independent_evidence_paths in verdict")

    executor_paths = _collect_executor_paths(handoff_raw)
    resolved_ev_paths: list[str] = []
    for raw in ev_paths_raw:
        if not isinstance(raw, str) or not raw.strip():
            raise GateError(EXIT_USAGE, "usage_error", "independent_evidence_paths entries must be non-empty strings")
        ep = _ensure_off_repo(Path(raw), "independent evidence")
        if not ep.exists():
            raise GateError(EXIT_UNVERIFIED, "unverified", f"Independent evidence path missing on disk: {ep}")
        if _overlaps_executor(ep, executor_paths):
            raise GateError(
                EXIT_UNVERIFIED,
                "unverified",
                f"Reviewer isolation violation: independent evidence overlaps executor artifact/script: {ep}",
            )
        resolved_ev_paths.append(str(ep))

    prod_handoff = verdict.get("production_only_handoff")
    release_handoff_outcome, missing_prod_items = _evaluate_release_handoff(
        brief["production_only_items"], prod_handoff
    )
    release_observations = verdict.get("release_observations")
    if release_observations is not None and not isinstance(release_observations, list):
        raise GateError(EXIT_USAGE, "usage_error", "release_observations must be a list when provided")

    items = verdict.get("items")
    if not isinstance(items, list):
        raise GateError(EXIT_USAGE, "usage_error", "Verdict missing 'items' list")
    entries_by_id: dict[str, list[dict[str, Any]]] = {}
    for entry in items:
        if not isinstance(entry, dict) or not str(entry.get("id") or "").strip():
            raise GateError(EXIT_USAGE, "usage_error", "Each verdict item must be an object with non-empty 'id'")
        item_id = str(entry["id"]).strip()
        status = str(entry.get("status") or "").strip().lower()
        if status not in ALLOWED_ITEM_STATUSES:
            raise GateError(EXIT_USAGE, "usage_error", f"Item {item_id} has invalid status: {status!r}")
        entries_by_id.setdefault(item_id, []).append(entry)

    required_by_id: dict[str, list[str]] = brief["required_surfaces"]
    artifact_surfaces: dict[Path, set[str]] = {}
    evaluated_items: list[dict[str, Any]] = []
    failed_ids: list[str] = []
    unverified_ids: list[str] = []
    passed_count = 0
    applicable_count = 0

    for gate_id in brief["hard_gate_ids"]:
        req_surfaces = list(required_by_id.get(gate_id) or [])
        req_set = set(req_surfaces)
        gate_entries = entries_by_id.get(gate_id) or []
        if not gate_entries:
            unverified_ids.append(gate_id)
            evaluated_items.append(
                {
                    "id": gate_id,
                    "required_surfaces": req_surfaces,
                    "observed_surfaces": [],
                    "missing_surfaces": req_surfaces,
                    "derived_status": "unverified",
                    "reason": "missing from verdict",
                }
            )
            continue

        if all(str(e["status"]).strip().lower() == "not_applicable" for e in gate_entries):
            if any(not str(e.get("reason") or "").strip() for e in gate_entries):
                unverified_ids.append(gate_id)
                evaluated_items.append(
                    {
                        "id": gate_id,
                        "required_surfaces": req_surfaces,
                        "observed_surfaces": [],
                        "missing_surfaces": req_surfaces,
                        "derived_status": "unverified",
                        "reason": "not_applicable missing reason",
                    }
                )
            else:
                evaluated_items.append(
                    {
                        "id": gate_id,
                        "required_surfaces": req_surfaces,
                        "observed_surfaces": [],
                        "missing_surfaces": [],
                        "derived_status": "not_applicable",
                    }
                )
            continue

        applicable_count += 1
        obs_pairs = _expand_item_observations(gate_entries)
        obs_results = [
            _evaluate_observation(
                obs_status,
                obs_spec,
                required_set=req_set,
                artifact_surfaces=artifact_surfaces,
                executor_paths=executor_paths,
                candidate_sha=brief["candidate_sha"],
                plan_sha256=brief["plan_sha256"],
            )
            for obs_status, obs_spec in obs_pairs
        ]

        passed_surfaces = {o["surface"] for o in obs_results if o["derived_status"] == "passed" and o["surface"]}
        observed_surfaces = sorted(
            {o["surface"] for o in obs_results if o["derived_status"] in ("passed", "failed") and o["surface"]}
        )
        missing_surfaces = sorted(req_set - passed_surfaces)
        has_failed = any(o["derived_status"] == "failed" for o in obs_results)
        has_unverified = any(o["derived_status"] == "unverified" for o in obs_results)

        if has_failed:
            failed_ids.append(gate_id)
            item_status = "failed"
        elif missing_surfaces or has_unverified or not passed_surfaces:
            unverified_ids.append(gate_id)
            item_status = "unverified"
        else:
            passed_count += 1
            item_status = "passed"

        evaluated_items.append(
            {
                "id": gate_id,
                "required_surfaces": req_surfaces,
                "observed_surfaces": observed_surfaces,
                "missing_surfaces": missing_surfaces,
                "derived_status": item_status,
                "observations": obs_results,
            }
        )

    if failed_ids:
        feature_outcome = "failed"
    elif unverified_ids or applicable_count == 0:
        feature_outcome = "unverified"
    else:
        feature_outcome = "passed"

    if feature_outcome == "failed":
        derived = "failed"
        code = EXIT_FAILED
    elif feature_outcome == "unverified" or release_handoff_outcome == "unverified":
        derived = "unverified"
        code = EXIT_UNVERIFIED
    else:
        derived = "passed"
        code = EXIT_PASSED

    claimed = str(verdict.get("outcome") or "").strip().lower()
    claim_mismatch = bool(claimed and claimed != derived)
    if claim_mismatch and code == EXIT_PASSED:
        derived = "unverified"
        code = EXIT_UNVERIFIED

    return {
        "outcome": derived,
        "exit_code": code,
        "feature_outcome": feature_outcome,
        "release_handoff_outcome": release_handoff_outcome,
        "missing_production_only_items": missing_prod_items,
        "claimed_outcome": claimed,
        "claim_mismatch": claim_mismatch,
        "candidate_sha": v_sha,
        "plan_sha256": v_plan_sha256,
        "acceptance_target": v_target,
        "lane": v_lane,
        "required_surfaces": required_by_id,
        "evidence_coverage": f"{passed_count}/{applicable_count}",
        "failed_ids": failed_ids,
        "unverified_ids": unverified_ids,
        "items": evaluated_items,
        "independent_evidence_paths": resolved_ev_paths,
        "production_only_handoff": prod_handoff,
        "release_observations": release_observations or [],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="handoff_gate.py", description="Robin acceptance handoff gate")
    sub = parser.add_subparsers(dest="command", required=True)

    p_lock = sub.add_parser("lock", help="Validate and SHA-256-lock an off-repo acceptance-plan.md")
    p_lock.add_argument("plan", type=Path)
    p_lock.add_argument("--sha256-out", type=Path, default=None)

    p_verify = sub.add_parser("verify-plan", help="Verify locked acceptance-plan.md against SHA-256")
    p_verify.add_argument("plan", type=Path)
    p_verify.add_argument("--sha256", default="")
    p_verify.add_argument("--sha256-file", type=Path, default=None)

    p_handoff = sub.add_parser("check-handoff", help="Validate READY_FOR_VERIFICATION handoff and emit Phase-1 brief")
    p_handoff.add_argument("handoff", type=Path)
    p_handoff.add_argument("--repo", type=Path, default=None)
    p_handoff.add_argument("--expect-sha", default="")
    p_handoff.add_argument("--remote", default="", help="Verify candidate_sha is pushed to <remote>/<branch>")
    p_handoff.add_argument("--reviewer-view", action="store_true", help="Emit isolated Phase-1 reviewer brief only")

    p_verdict = sub.add_parser("check-verdict", help="Validate reviewer verdict, isolation, coverage, and semantics")
    p_verdict.add_argument("verdict", type=Path)
    p_verdict.add_argument("--handoff", type=Path, required=True)
    p_verdict.add_argument("--expect-sha", default="")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "lock":
            result = lock_plan(args.plan, sha256_out=args.sha256_out)
        elif args.command == "verify-plan":
            result = verify_plan(args.plan, expected_sha256=args.sha256, sha256_file=args.sha256_file)
        elif args.command == "check-handoff":
            result = check_handoff(
                args.handoff,
                repo=args.repo,
                expect_sha=args.expect_sha,
                remote=args.remote,
                reviewer_view=args.reviewer_view,
            )
        else:
            result = check_verdict(args.verdict, args.handoff, expect_sha=args.expect_sha)
    except GateError as e:
        payload: dict[str, Any] = {"outcome": e.outcome, "exit_code": e.code, "error": e.message}
        if e.details:
            payload["details"] = e.details
        _emit(payload)
        return e.code
    _emit(result)
    return int(result["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
