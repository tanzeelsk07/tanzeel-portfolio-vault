"""Command-line interface for ue5-gamedev-qa-framework."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ue5_qa.regression.comparator import compare_builds
from ue5_qa.rubric_grader.grader import grade_submission
from ue5_qa.schemas import RubricLanguage, UefnAuditRequest
from ue5_qa.telemetry.analyzer import analyze_frames, parse_trace_csv, parse_trace_json
from ue5_qa.telemetry.uefn_audit import audit_uefn_island


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ue5-qa", description="UE5 & UEFN telemetry, regression CI, and rubric QA CLI.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_tel = sub.add_parser("analyze-trace", help="Analyze an Unreal Insights CSV or JSON frame trace.")
    p_tel.add_argument("trace_path", type=Path)
    p_tel.add_argument("--build-id", default="cli-capture")

    p_reg = sub.add_parser("compare", help="Compare baseline and candidate telemetry traces.")
    p_reg.add_argument("baseline", type=Path)
    p_reg.add_argument("candidate", type=Path)

    p_uefn = sub.add_parser("audit-uefn", help="Audit a UEFN memory/audio JSON manifest.")
    p_uefn.add_argument("manifest_path", type=Path)

    p_rub = sub.add_parser("grade", help="Run static rubric checks on a C++ or Verse source file.")
    p_rub.add_argument("source_path", type=Path)
    p_rub.add_argument("--language", choices=["cpp", "verse"], default=None)

    args = parser.parse_args(argv)

    if args.command == "analyze-trace":
        raw_text = args.trace_path.read_text(encoding="utf-8")
        frames, warnings = parse_trace_csv(raw_text) if args.trace_path.suffix.lower() == ".csv" else parse_trace_json(raw_text)
        report = analyze_frames(frames, build_id=args.build_id, parse_warnings=warnings)
        print(json.dumps(report.model_dump(), indent=2))
        return 0

    if args.command == "compare":
        b_raw = args.baseline.read_text(encoding="utf-8")
        c_raw = args.candidate.read_text(encoding="utf-8")
        b_frames, b_warn = parse_trace_csv(b_raw) if args.baseline.suffix.lower() == ".csv" else parse_trace_json(b_raw)
        c_frames, c_warn = parse_trace_csv(c_raw) if args.candidate.suffix.lower() == ".csv" else parse_trace_json(c_raw)
        base_rep = analyze_frames(b_frames, build_id=args.baseline.stem, parse_warnings=b_warn)
        cand_rep = analyze_frames(c_frames, build_id=args.candidate.stem, parse_warnings=c_warn)
        reg_rep = compare_builds(base_rep, cand_rep)
        print(json.dumps(reg_rep.model_dump(), indent=2))
        return 2 if reg_rep.gate == "FAIL" else 0

    if args.command == "audit-uefn":
        payload = json.loads(args.manifest_path.read_text(encoding="utf-8"))
        audit_req = UefnAuditRequest.model_validate(payload)
        audit_rep = audit_uefn_island(audit_req)
        print(json.dumps(audit_rep.model_dump(), indent=2))
        return 2 if audit_rep.gate == "FAIL" else 0

    lang: RubricLanguage = args.language or ("verse" if args.source_path.suffix.lower() == ".verse" else "cpp")
    grade_rep = grade_submission(args.source_path.read_text(encoding="utf-8"), lang, filename=args.source_path.name)
    print(json.dumps(grade_rep.model_dump(), indent=2))
    return 1 if grade_rep.verdict == "REJECT" else 0


if __name__ == "__main__":
    raise SystemExit(main())
