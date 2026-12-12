"""Local session evidence. Verification reads signed results and never runs proof jobs."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
from typing import Any


class ValidationError(ValueError):
    """A required record is invalid or cannot be verified."""


def canonical_json(value: Any) -> bytes:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)
    return (text + "\n").encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise ValidationError(f"Cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValidationError(f"Expected a JSON object in {path}")
    return value


def resolve_inside(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative.strip() or Path(relative).anchor:
        raise ValidationError("Expected a project-relative path")
    result = (root / relative).resolve()
    if not result.is_relative_to(root.resolve()):
        raise ValidationError(f"Path outside project: {relative}")
    return result


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, filename = tempfile.mkstemp(dir=path.parent)
    staged = Path(filename)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def _require(ok: bool, field: str) -> None:
    if not ok:
        raise ValidationError(f"Invalid or stale kernel evidence: {field}")


def _strings(values: Any, label: str, required: bool = False) -> list[str]:
    _require(isinstance(values, list) and (not required or bool(values))
             and all(isinstance(s, str) and s.strip() for s in values), label)
    return values


def _inventory(project: Path, policy: dict, receipt: Path) -> list[dict]:
    lock = (resolve_inside(project, policy["lock_path"]) if policy.get("lock_path") is not None
            else receipt.with_name(receipt.name + ".lock"))
    exclude = _strings(policy.get("exclude_globs", []), "exclude_globs")
    files = {}
    for pattern in _strings(policy.get("input_globs"), "input_globs", True):
        glob = pattern.replace("\\", "/")
        _require(not Path(glob).anchor and ".." not in PurePosixPath(glob).parts, pattern)
        found = False
        for source in project.glob(glob):
            if not source.is_file():
                continue
            found = True
            path = source.resolve()
            _require(path.is_relative_to(project), "input escapes project")
            rel = path.relative_to(project).as_posix()
            if rel.startswith(".git/") or any(
                PurePosixPath(rel).match(g.replace("\\", "/")) for g in exclude
            ):
                continue
            _require(path not in (lock, receipt), "receipt or lock in proof inputs")
            files[rel] = path
        _require(found, f"no inputs matched {pattern}")
    _require(bool(files), "empty input inventory")
    return [{"path": rel, "sha256": sha256_file(path), "size": path.stat().st_size}
            for rel, path in sorted(files.items())]


def verify_verification_receipt(project: Path, policy_relative: str, *,
                                key_path: Path | None = None) -> dict:
    """Check a v1 kernel receipt against a separately trusted local key and live files."""
    project = project.resolve()
    policy_path = resolve_inside(project, policy_relative)
    policy = load_json(policy_path)
    receipt_path = resolve_inside(project, policy.get("receipt_path"))
    record = load_json(receipt_path)
    selected = key_path or os.environ.get("PROOF_ENGINE_VERIFICATION_KEY")
    if not selected:
        raise ValidationError("Specify a trusted verification key with --key or PROOF_ENGINE_VERIFICATION_KEY")
    key = Path(selected).expanduser().read_bytes()
    _require(len(key) >= 32, "verification key length")
    signature = record.pop("signature", None)
    signer = record.get("signer")
    key_id = sha256_bytes(key)[:16]
    _require(isinstance(signer, dict) and signer.get("scheme") == "hmac-sha256"
             and signer.get("key_id") == key_id, "signer")
    expected = hmac.digest(key, canonical_json(record), "sha256").hex()
    _require(isinstance(signature, str) and signature.isascii()
             and hmac.compare_digest(signature, expected), "signature")

    for field in ("schema_version", "receipt_id", "trust_mode", "attestation_class", "kernel_contract"):
        _require(field in policy and record.get(field) == policy[field], field)
    _require(policy["schema_version"] == 1 and policy.get("bind_git_head", True) is True
             and policy["trust_mode"] == "kernel-only", "kernel-only policy")
    _require(isinstance(policy["receipt_id"], str) and policy["receipt_id"].strip(), "receipt_id")
    kernel = policy["kernel_contract"]
    _require(isinstance(kernel, dict) and kernel.get("trust_zero") is True, "trust_zero")
    _strings(kernel.get("endpoint_declarations"), "endpoints", True)
    _strings(kernel.get("allowed_axioms"), "allowed_axioms")
    archives = policy.get("archive_evidence", [])
    _require(policy["attestation_class"] in ("current-only", "release-archive")
             and isinstance(archives, list) and record.get("archive_evidence", []) == archives
             and (policy["attestation_class"] == "current-only" or bool(archives)), "archive evidence")
    for entry in archives:
        _require(isinstance(entry, dict) and str(entry.get("uri")).startswith("https://")
                 and re.fullmatch(r"[a-fA-F0-9]{64}", str(entry.get("sha256"))), "archive digest")

    try:
        head = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=project, capture_output=True,
                              text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValidationError("Cannot check Git HEAD for this receipt") from exc
    revision = head.stdout.strip()
    _require(head.returncode == 0 and re.fullmatch("[a-f0-9]{40}", revision), "Git HEAD")
    files = _inventory(project, policy, receipt_path)
    scope = dict(policy_path=policy_path.relative_to(project).as_posix(),
                 policy_sha256=sha256_bytes(canonical_json(policy)), git_head=revision,
                 inputs=files, input_file_count=len(files),
                 input_manifest_sha256=sha256_bytes(canonical_json(files)))
    _require(scope == record.get("scope"), "policy, Git HEAD or input bytes changed")

    command = policy.get("command")
    _require(isinstance(command, dict), "command")
    argv = _strings(command.get("argv"), "argv", True)
    cwd = resolve_inside(project, command.get("cwd", ".")).relative_to(project).as_posix()
    _require(record.get("command") == {"argv": argv, "cwd": cwd}, "command identity")
    run = record.get("execution")
    _require(isinstance(run, dict) and run.get("exit_code") == 0
             and isinstance(run.get("duration_ms"), int) and run["duration_ms"] >= 0
             and all(isinstance(run.get(k), str) and run[k].strip() for k in ("started_at", "completed_at"))
             and re.fullmatch("[0-9a-f]{64}", str(run.get("output_sha256"))), "execution")
    _require(run.get("required_output_tokens_observed") ==
             _strings(command.get("required_output_tokens"), "required tokens", True), "output")
    _require(run.get("forbidden_output_tokens_absent") ==
             _strings(command.get("forbidden_output_tokens", []), "forbidden tokens"), "output")
    agent = record.get("agent")
    _require(isinstance(agent, dict) and all(isinstance(agent.get(k), str) and agent[k].strip()
             for k in ("agent_id", "agent_runtime", "thread_id")), "runner identity")
    return dict(status="valid", receipt_id=record["receipt_id"], receipt_path=policy["receipt_path"],
                scope_sha256=sha256_bytes(canonical_json(scope)), git_head=revision,
                input_file_count=len(files), completed_at=run["completed_at"],
                agent_id=agent["agent_id"], key_id=key_id)


def ai_authorship_hits(text: str) -> list[str]:
    """Flag model bylines and generation stamps while allowing tool disclosures."""
    model = (r"(?<![A-Za-z0-9_])(?:(?:OpenAI\s+)?(?:Codex|ChatGPT|GPT(?:-[\d.]+)?|Copilot)"
             r"|(?:Gemini|Claude)(?:\s+[\d.]+)?|(?:an?\s+)?(?:AI|LLM|artificial[- ]intelligence"
             r"|large[- ]language[- ]model)(?:\s+(?:model|system|agent))?)(?![A-Za-z0-9_])")
    hits = set()
    if re.search(r"(?im)^[ \t%#;/*-]*(?:(?:generated|written|produced|created|authored)\s+by\s+"
                 + model + r"|由\s*" + model + r"\s*(?:生成|撰写|创作))[。.! \t]*$", text):
        hits.add("ai-generation-stamp")
    if re.search(model + r"\s*(?:(?:is|was|serves?\s+as)\s+(?:an?\s+|the\s+)?(?:co[- ]?)?author\b"
                 r"|(?:是|作为)(?:共同)?作者)", text, re.I):
        hits.add("ai-author-claim")
    for kind, pattern in (
        ("ai-author-credit", r"(?im)^[ \t]*(?:authors?|by|作者)[ \t:：=-]+([^\n]+)$"),
        ("ai-author-metadata", r"(?i)(?:\\author(?:\[[^\]]*\])?|\bpdfauthor\s*=\s*)\{([^{}]*)\}"),
    ):
        for line in re.findall(pattern, text):
            for part in re.split(r"\\and\b|\\\\|[;&、\n]|\band\b", line, flags=re.I):
                entry = part.strip(" \t.,")
                if any(m.group().lower() not in {"ai", "claude", "gemini"} or m.group() == entry
                       for m in re.finditer(model, entry, re.I)):
                    hits.add(kind)
    return sorted(hits)
