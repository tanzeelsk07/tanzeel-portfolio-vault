"""Command-line interface for multilingual-ai-eval-annotation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .annotation import compute_iaa_summary, rank_pairwise_votes
from .coding_grader import grade_submission
from .config import get_settings
from .multilingual import audit_multilingual
from .pipelines import estimate_token_budget, inspect_prompt_guardrails, run_regression_matrix
from .schemas import (
    CodeGradeRequest,
    GuardrailRequest,
    MultilingualAuditRequest,
    PairwiseVoteInput,
    TokenBudgetRequest,
)
from .storage import AnnotationStore


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="ai-eval-suite",
        description="RLHF evaluation, IAA statistics, Coding-AI grader, and EN/HI/MR multilingual NLP CLI.",
    )
    sub = ap.add_subparsers(dest="command", required=True)

    p_iaa = sub.add_parser("iaa", help="Compute Cohen/Fleiss/Krippendorff IAA from JSON matrix.")
    p_iaa.add_argument("--matrix", required=True, type=Path)
    p_iaa.add_argument("--mode", choices=("nominal", "ordinal"), default="nominal")

    p_lb = sub.add_parser("leaderboard", help="Compute Elo + Bradley-Terry leaderboard from votes JSON.")
    p_lb.add_argument("--votes", required=True, type=Path)

    p_code = sub.add_parser("grade-code", help="Run AST + API grounding + optional sandbox grading.")
    p_code.add_argument("--file", required=True, type=Path)
    p_code.add_argument("--language", default="python")
    p_code.add_argument("--tests", type=Path, default=None)
    p_code.add_argument("--sandbox", action="store_true")

    p_ml = sub.add_parser("multilingual", help="Profile EN/HI/MR script, CMI, and parity.")
    p_ml.add_argument("--source", required=True)
    p_ml.add_argument("--target", default=None)

    p_gr = sub.add_parser("guardrails", help="Inspect prompt text for injection patterns.")
    p_gr.add_argument("--text", required=True)

    p_bud = sub.add_parser("budget", help="Estimate batch LLM token cost.")
    p_bud.add_argument("--cases", type=int, required=True)
    p_bud.add_argument("--in-tok", type=int, required=True)
    p_bud.add_argument("--out-tok", type=int, required=True)
    p_bud.add_argument("--price-in", type=float, required=True)
    p_bud.add_argument("--price-out", type=float, required=True)
    p_bud.add_argument("--cache-hit", type=float, default=0.0)

    sub.add_parser("matrix", help="Run deterministic 40-case regression matrix.")

    p_exp = sub.add_parser("export-rlhf", help="Export SQLite WAL store datasets.")
    p_exp.add_argument("--dataset", choices=("ratings", "pairwise", "coding"), default="pairwise")
    p_exp.add_argument("--format", choices=("jsonl", "csv"), default="jsonl")
    p_exp.add_argument("--db", type=Path, default=None)

    p_oa = sub.add_parser("openapi", help="Export OpenAPI 3.1 schema JSON.")
    p_oa.add_argument("--out", type=Path, default=None)

    p_srv = sub.add_parser("serve", help="Run FastAPI server.")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8005)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "iaa":
        matrix = json.loads(args.matrix.read_text(encoding="utf-8"))
        print(compute_iaa_summary(matrix, metric_mode=args.mode).model_dump_json(indent=2))
        return 0
    if args.command == "leaderboard":
        raw_votes = json.loads(args.votes.read_text(encoding="utf-8"))
        votes = [PairwiseVoteInput.model_validate(v) for v in raw_votes]
        print(rank_pairwise_votes(votes).model_dump_json(indent=2))
        return 0
    if args.command == "grade-code":
        tests = args.tests.read_text(encoding="utf-8") if args.tests else None
        req = CodeGradeRequest(
            submission_id=args.file.stem,
            language=args.language,
            code=args.file.read_text(encoding="utf-8"),
            test_code=tests,
            run_sandbox=bool(args.sandbox),
        )
        print(grade_submission(req).model_dump_json(indent=2))
        return 0
    if args.command == "multilingual":
        print(audit_multilingual(MultilingualAuditRequest(source_text=args.source, target_text=args.target)).model_dump_json(indent=2))
        return 0
    if args.command == "guardrails":
        print(inspect_prompt_guardrails(GuardrailRequest(text=args.text).text).model_dump_json(indent=2))
        return 0
    if args.command == "budget":
        budget_req = TokenBudgetRequest(
            cases=args.cases,
            in_tokens=args.in_tok,
            out_tokens=args.out_tok,
            price_in_per_million=args.price_in,
            price_out_per_million=args.price_out,
            cache_hit_rate=args.cache_hit,
        )
        print(estimate_token_budget(budget_req).model_dump_json(indent=2))
        return 0
    if args.command == "matrix":
        print(json.dumps(run_regression_matrix(), indent=2))
        return 0
    if args.command == "export-rlhf":
        store = AnnotationStore(args.db or get_settings().db_path)
        print(store.export_dataset(args.dataset, fmt=args.format), end="")
        return 0
    if args.command == "openapi":
        from .api.app import create_app

        spec = json.dumps(create_app().openapi(), indent=2) + "\n"
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(spec, encoding="utf-8")
        else:
            print(spec, end="")
        return 0
    if args.command == "serve":
        import uvicorn

        from .api.app import create_app

        uvicorn.run(create_app(), host=args.host, port=args.port)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
