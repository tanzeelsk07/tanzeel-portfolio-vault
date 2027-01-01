# Example AI-training rubric validator (syntactically valid Python 3)
from dataclasses import dataclass
from typing import List

@dataclass
class CodeReviewCase:
    case_id: str
    severity: str
    bug_class: str
    expected_fix: str

CASES: List[CodeReviewCase] = [
    CodeReviewCase("wb-1", "CRITICAL", "GC_DANGLING_PTR", "TWeakObjectPtr<AActor> + Get() guard"),
    CodeReviewCase("wb-2", "HIGH", "ANIM_THREAD_RACE", "Cache velocity in NativeUpdateAnimation"),
    CodeReviewCase("wb-3", "MEDIUM", "SYNC_LOAD_HITCH", "FStreamableManager::RequestAsyncLoad"),
    CodeReviewCase("wb-4", "HIGH", "VERSE_COROUTINE_LEAK", "Wrap siblings in race: block"),
]

if __name__ == "__main__":
    for c in CASES:
        print(f"[{c.severity}] {c.case_id}: {c.bug_class} -> {c.expected_fix}")
