#!/usr/bin/env python3
"""Deterministic Auditor Mode 1 capture script for Design House.

Extracts run metadata from a Design House blackboard spec and optional CLI
flags, computes a deterministic SHA-256 prompt_hash over the active Design
House role/skill files, and appends one JSONL record to an external persistent
metrics file (default: ~/.design-house/design-house-runs.jsonl).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any


DEFAULT_METRICS_PATH = Path.home() / ".design-house" / "design-house-runs.jsonl"


def compute_prompt_hash(prompt_files: list[Path]) -> str | None:
    existing = sorted((p.resolve() for p in prompt_files if p.is_file()), key=str)
    if not existing:
        return None
    h = hashlib.sha256()
    for path in existing:
        h.update(path.name.encode("utf-8"))
        h.update(b"\0")
        h.update(path.read_bytes())
        h.update(b"\0")
    return f"sha256:{h.hexdigest()[:16]}"


def parse_blackboard(blackboard_path: Path | None) -> dict[str, Any]:
    parsed: dict[str, Any] = {
        "run_id": None,
        "status": None,
        "checkpoint_revisions": {"spec": 0, "stubs": 0, "dossier": 0},
        "arbitration_rounds_logged": 0,
    }
    if not blackboard_path or not blackboard_path.is_file():
        return parsed

    text = blackboard_path.read_text(encoding="utf-8", errors="replace")

    m_run = re.search(r"^\s*-\s*Run ID:\s*(.+?)\s*$", text, re.MULTILINE)
    if m_run:
        parsed["run_id"] = m_run.group(1).strip()

    m_status = re.search(r"^\s*-\s*Status:\s*(.+?)\s*$", text, re.MULTILINE)
    if m_status:
        parsed["status"] = m_status.group(1).strip()

    m_rev = re.search(r"^\s*-\s*Checkpoint Revisions:\s*(\{.*?\})\s*$", text, re.MULTILINE)
    if m_rev:
        raw = m_rev.group(1).strip()
        # Accept strict JSON or JS-like unquoted keys { spec: 0, stubs: 1, dossier: 0 }
        try:
            parsed["checkpoint_revisions"] = json.loads(raw)
        except json.JSONDecodeError:
            fixed = re.sub(r"(\b[a-zA-Z_][a-zA-Z0-9_]*\b)\s*:", r'"\1":', raw)
            try:
                parsed["checkpoint_revisions"] = json.loads(fixed)
            except json.JSONDecodeError:
                pass

    rounds = re.findall(r"^\s*-\s*Round\s+\d+\s*:", text, re.MULTILINE)
    parsed["arbitration_rounds_logged"] = len(rounds)
    return parsed


def parse_json_arg(raw: str | None, default: Any) -> Any:
    if raw is None or raw == "":
        return default
    return json.loads(raw)


def discover_default_prompt_files() -> list[Path]:
    script_dir = Path(__file__).resolve().parent
    plugin_root = script_dir.parent.parent.parent
    candidates = [
        plugin_root / "skills" / "design-house" / "SKILL.md",
        plugin_root / "agents" / "coder.md",
        plugin_root / "agents" / "test-writer.md",
        plugin_root / "agents" / "auditor.md",
    ]
    return [p for p in candidates if p.is_file()]


def build_record(args: argparse.Namespace) -> dict[str, Any]:
    bb = parse_blackboard(Path(args.blackboard) if args.blackboard else None)
    now_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    run_id = args.run_id or bb["run_id"] or f"run-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    outcome = args.outcome or (bb["status"] if bb["status"] in {"done", "escalated", "aborted"} else "done")

    prompt_files = [Path(p) for p in args.prompt_file] if args.prompt_file else discover_default_prompt_files()
    prompt_hash = args.prompt_hash or compute_prompt_hash(prompt_files)

    model_config = parse_json_arg(
        args.model_config_json,
        {
            "tech_lead": None,
            "coder": None,
            "test_writer": None,
            "auditor_capture": "capture_run.py",
        },
    )
    failure_counts = parse_json_arg(
        args.failure_counts_json,
        {"coder_bug": 0, "test_bug": 0, "spec_gap": 0},
    )
    tokens_by_role = parse_json_arg(
        args.tokens_json,
        {"tech_lead": None, "coder": None, "test_writer": None, "auditor": None},
    )
    blocked_events = parse_json_arg(args.blocked_events_json, [])
    checkpoints_skipped = parse_json_arg(args.checkpoints_skipped_json, [])
    checkpoint_revisions = parse_json_arg(args.checkpoint_revisions_json, bb["checkpoint_revisions"])

    arbitration_rounds = (
        args.arbitration_rounds
        if args.arbitration_rounds is not None
        else bb["arbitration_rounds_logged"]
    )
    first_pass_green = (
        args.first_pass_green
        if args.first_pass_green is not None
        else (outcome == "done" and arbitration_rounds == 0)
    )

    has_harness_telemetry = (
        args.wall_clock_sec is not None
        or args.blind_read_leaks is not None
        or any(v is not None for v in tokens_by_role.values())
    )

    return {
        "run_id": run_id,
        "timestamp_utc": now_utc,
        "repo": args.repo or os.path.basename(os.getcwd()),
        "outcome": outcome,
        "versioning": {
            "spec_version": args.spec_version,
            "prompt_hash": prompt_hash,
            "model_config": model_config,
        },
        "quality": {
            "first_pass_green": first_pass_green,
            "arbitration_rounds": arbitration_rounds,
            "failure_counts": failure_counts,
            "post_handoff_rework_commits": None,
        },
        "efficiency": {
            "wall_clock_sec": args.wall_clock_sec,
            "tokens_by_role": tokens_by_role,
            "unslop_run": bool(args.unslop_run),
            "unslop_regressed": bool(args.unslop_regressed),
        },
        "protocol_adherence": {
            "path_violations": args.path_violations,
            "blind_read_leaks": args.blind_read_leaks,
            "blocked_events": blocked_events,
            "checkpoints_skipped": checkpoints_skipped,
        },
        "human_friction": {
            "checkpoint_revisions": checkpoint_revisions,
            "post_handoff_human_edits": None,
        },
        "telemetry_source": "artifacts_plus_harness" if has_harness_telemetry else "artifacts_only",
    }


def str_to_opt_bool(val: str) -> bool:
    lowered = val.strip().lower()
    if lowered in {"1", "true", "yes"}:
        return True
    if lowered in {"0", "false", "no"}:
        return False
    raise argparse.ArgumentTypeError(f"Expected boolean, got: {val}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Append a Design House run record to JSONL.")
    parser.add_argument("--blackboard", help="Path to ephemeral blackboard spec Markdown file.")
    parser.add_argument("--metrics-file", default=str(DEFAULT_METRICS_PATH), help="Target JSONL path.")
    parser.add_argument("--run-id", help="Override Run ID.")
    parser.add_argument("--repo", help="Target repository name.")
    parser.add_argument("--outcome", choices=["done", "escalated", "aborted"], help="Run outcome.")
    parser.add_argument("--spec-version", default="1.0.0-draft", help="Design House spec version.")
    parser.add_argument("--prompt-hash", help="Override SHA-256 prompt hash.")
    parser.add_argument("--prompt-file", action="append", help="Prompt file(s) to hash (repeatable).")
    parser.add_argument("--model-config-json", help="JSON object of role -> model id.")
    parser.add_argument("--first-pass-green", type=str_to_opt_bool, default=None)
    parser.add_argument("--arbitration-rounds", type=int, default=None)
    parser.add_argument("--failure-counts-json", help="JSON object {coder_bug, test_bug, spec_gap}.")
    parser.add_argument("--wall-clock-sec", type=float, default=None)
    parser.add_argument("--tokens-json", help="JSON object {tech_lead, coder, test_writer, auditor}.")
    parser.add_argument("--unslop-run", action="store_true")
    parser.add_argument("--unslop-regressed", action="store_true")
    parser.add_argument("--path-violations", type=int, default=0)
    parser.add_argument("--blind-read-leaks", type=int, default=None)
    parser.add_argument("--blocked-events-json", help="JSON list of {worker, category}.")
    parser.add_argument("--checkpoints-skipped-json", help="JSON list of skipped checkpoint names.")
    parser.add_argument("--checkpoint-revisions-json", help="JSON object {spec, stubs, dossier}.")
    parser.add_argument("--dry-run", action="store_true", help="Print JSON record without writing.")
    args = parser.parse_args(argv)

    try:
        record = build_record(args)
        line = json.dumps(record, separators=(",", ":"), ensure_ascii=True)
        if args.dry_run:
            print(line)
            return 0
        out_path = Path(args.metrics_file).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        print(json.dumps({"status": "logged", "run_id": record["run_id"], "metrics_file": str(out_path)}))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "warning", "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
