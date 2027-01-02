"""Static rubric rules and grader for UE5 C++ and UEFN Verse submissions."""

from ue5_qa.rubric_grader.grader import grade_submission, strip_cpp_comments, strip_verse_comments
from ue5_qa.rubric_grader.rules import RUBRIC_RULES, get_rules_by_language

__all__ = [
    "RUBRIC_RULES",
    "get_rules_by_language",
    "grade_submission",
    "strip_cpp_comments",
    "strip_verse_comments",
]
