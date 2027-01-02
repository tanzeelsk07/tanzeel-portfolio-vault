"""Tests for C++/Verse static rubric grader AND verification of consolidated reference code."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from ue5_qa.exceptions import RubricInputError
from ue5_qa.rubric_grader.grader import grade_submission, strip_cpp_comments, strip_verse_comments
from ue5_qa.rubric_grader.rules import get_rules_by_language

ROOT = Path(__file__).resolve().parent.parent


def test_consolidated_ue5_plugin_passes_rubric_cleanly() -> None:
    src_dir = ROOT / "ue5_plugin" / "CombatArchitecturePlugin" / "Source" / "CombatArchitecture"
    cpp_files = sorted([*src_dir.rglob("*.h"), *src_dir.rglob("*.cpp")])
    assert len(cpp_files) >= 22
    for path in cpp_files:
        report = grade_submission(path.read_text(encoding="utf-8"), "cpp", filename=path.name)
        assert report.verdict == "PASS", f"{path.name} failed rubric: {report.findings}"
        assert report.score == 100.0


def test_consolidated_uefn_verse_passes_rubric_cleanly() -> None:
    verse_dir = ROOT / "uefn_verse"
    verse_files = sorted(verse_dir.glob("*.verse"))
    assert len(verse_files) == 10
    for path in verse_files:
        report = grade_submission(path.read_text(encoding="utf-8"), "verse", filename=path.name)
        assert report.verdict == "PASS", f"{path.name} failed rubric: {report.findings}"
        assert report.score == 100.0


def test_migrated_eval_rubric_loader() -> None:
    eval_dir = ROOT / "ue5_plugin" / "CombatArchitecturePlugin" / "Evaluation"
    sys.path.insert(0, str(eval_dir))
    import eval_rubric  # type: ignore[import-not-found]

    cases = eval_rubric.load_review_cases()
    assert len(cases) >= 8


def test_rules_and_comment_strippers() -> None:
    assert len(get_rules_by_language()) == 8
    assert len(get_rules_by_language("cpp")) == 5
    assert len(get_rules_by_language("verse")) == 3

    cpp_in = 'int a = 1; // LoadSynchronous()\n/* block\nAActor* p; */\nconst char* s = "x\\"y";\n'
    stripped_cpp = strip_cpp_comments(cpp_in)
    assert "LoadSynchronous" not in stripped_cpp
    assert "AActor" not in stripped_cpp
    assert stripped_cpp.count("\n") == cpp_in.count("\n")

    vs_in = 'x := 1 # loop:\n<# outer <# nested #> still #>\nmsg := "a\\"b\\n"\n'
    stripped_vs = strip_verse_comments(vs_in)
    assert "loop:" not in stripped_vs
    assert "nested" not in stripped_vs
    assert stripped_vs.count("\n") == vs_in.count("\n")


def test_rubric_detects_all_defect_classes_and_error_handling() -> None:
    with pytest.raises(RubricInputError):
        grade_submission("x = 1", "python")  # type: ignore[arg-type]

    cpp_corpus = json.loads((ROOT / "data" / "rubric_corpus.json").read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in cpp_corpus}

    assert any(f.rule_id == "UE_GC_RAW_PTR" for f in grade_submission(by_id["cpp-bad-01"]["code"], "cpp").findings)
    assert any(f.rule_id == "UE_TICK_UNTHROTTLED" for f in grade_submission(by_id["cpp-bad-02"]["code"], "cpp").findings)
    assert any(f.rule_id == "UE_ANIM_THREAD_UNSAFE" for f in grade_submission(by_id["cpp-bad-03"]["code"], "cpp").findings)
    assert any(f.rule_id == "UE_SERVER_RPC_UNVALIDATED" for f in grade_submission(by_id["cpp-bad-04"]["code"], "cpp").findings)
    assert any(f.rule_id == "UE_SERVER_RPC_UNVALIDATED" for f in grade_submission(by_id["cpp-bad-05"]["code"], "cpp").findings)
    sync_rep = grade_submission(by_id["cpp-bad-06"]["code"], "cpp")
    assert sync_rep.verdict == "NEEDS_REVISION"
    assert any(f.rule_id == "UE_SYNC_LOAD_STALL" for f in sync_rep.findings)
    assert grade_submission(by_id["cpp-clean-02"]["code"], "cpp").verdict == "PASS"
    assert grade_submission(by_id["cpp-clean-04"]["code"], "cpp").verdict == "PASS"

    assert any(f.rule_id == "VERSE_UNBOUNDED_LOOP" for f in grade_submission(by_id["vs-bad-01"]["code"], "verse").findings)
    assert any(f.rule_id == "VERSE_OPTION_UNSAFE_UNWRAP" for f in grade_submission(by_id["vs-bad-02"]["code"], "verse").findings)
    assert any(f.rule_id == "VERSE_SHOP_NONATOMIC" for f in grade_submission(by_id["vs-bad-03"]["code"], "verse").findings)
    assert any(f.rule_id == "VERSE_OPTION_UNSAFE_UNWRAP" for f in grade_submission(by_id["vs-bad-04"]["code"], "verse").findings)
    assert grade_submission(by_id["vs-clean-02"]["code"], "verse").verdict == "PASS"
