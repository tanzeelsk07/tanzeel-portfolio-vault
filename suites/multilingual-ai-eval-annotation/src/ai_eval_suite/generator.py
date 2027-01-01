"""Deterministic synthetic generators for IAA cohorts, pairwise votes, coding tasks, and EN/HI/MR parity."""

from __future__ import annotations

import random
from typing import Any

_MODELS = ("model-alpha-70b", "model-bravo-34b", "model-charlie-8b", "model-delta-72b")
_MODEL_STRENGTH = {
    "model-delta-72b": 1.35,
    "model-alpha-70b": 1.15,
    "model-bravo-34b": 0.90,
    "model-charlie-8b": 0.60,
}

_PARITY_SEEDS: tuple[tuple[str, str, str, str], ...] = (
    (
        "Why did my refund show pending after 5 business days?",
        "5 कार्य दिवसों के बाद भी मेरा रिफंड लंबित क्यों दिख रहा है?",
        "5 दिवसांत माझा परतावा प्रलंबित का दिसत आहे?",
        "exact_parity",
    ),
    (
        "Check whether Tick is running every frame on distant actors.",
        "जाँचें कि क्या दूर के एक्टर्स पर हर फ्रेम में Tick चल रहा है।",
        "दूरच्या एक्टर्सवर प्रत्येक फ्रेममध्ये Tick चालू आहे का ते तपासा.",
        "exact_parity",
    ),
    (
        "Do not retry payment 2 times before checking the bank ledger.",
        "बैंक लेजर की जांच से पहले भुगतान 2 बार पुनः प्रयास न करें।",
        "बँक खाते तपासल्याशिवाय पेमेंट 2 वेळा पुन्हा करू नका.",
        "exact_parity",
    ),
    (
        "Your refund of Rs 1500 is confirmed within 3 days.",
        "आपका Rs 15000 का रिफंड 3 दिनों में कन्फर्म हो गया है।",
        "तुमचा 15000 रुपये परतावा 3 दिवसांत मिळेल.",
        "numeric_drift",
    ),
    (
        "Do not expose the API secret in client JavaScript bundles.",
        "क्लाइंट JavaScript बंडल में API सीक्रेट साझा करें।",
        "क्लायंट JavaScript बंडलमध्ये API सीक्रेट उघड करा.",
        "negation_flip",
    ),
    (
        "Mera refund 5 din se pending hai, please help.",
        "Mera rifand 5 din se pending nahi hai.",
        "माझा परतावा 5 दिवसांपासून प्रलंबित आहे.",
        "code_mixed",
    ),
)

_CODE_TEMPLATES: tuple[tuple[str, str, str, str], ...] = (
    (
        "clean_optimal",
        "python",
        "def add_items(a: int, b: int) -> int:\n    return a + b\n",
        "assert add_items(2, 3) == 5\nassert add_items(-1, 1) == 0\n",
    ),
    (
        "buggy_logic",
        "python",
        "def add_items(a: int, b: int) -> int:\n    return a - b\n",
        "assert add_items(2, 3) == 5\n",
    ),
    (
        "mutable_default",
        "python",
        "def collect(x: int, acc: list[int] = []) -> list[int]:\n    acc.append(x)\n    return acc\n",
        "assert collect(1) == [1]\n",
    ),
    (
        "insecure_eval",
        "python",
        "def calc(expr: str) -> object:\n    return eval(expr)\n",
        "assert calc('2+2') == 4\n",
    ),
    (
        "timeout_trap",
        "python",
        "def hang() -> None:\n    while True:\n        pass\nhang()\n",
        "assert True\n",
    ),
    (
        "hallucinated_api",
        "python",
        "import json\ndef parse(raw: str) -> dict:\n    return json.safe_loads(raw)\n",
        "assert True\n",
    ),
    (
        "cpp_raw_ptr",
        "cpp",
        "class AHero {\n  UStaticMeshComponent* Mesh;\n  void Load() { SoftRef.LoadSynchronous(); }\n};\n",
        "",
    ),
    (
        "sql_missing_where",
        "sql",
        "DELETE FROM payments;\n",
        "",
    ),
)


def generate_pairwise_votes(count: int, *, seed: int = 202706) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    votes: list[dict[str, Any]] = []
    langs = ("en", "hi", "mr", "hinglish", "mr_en")
    for idx in range(count):
        ma, mb = rng.sample(_MODELS, 2)
        sa, sb = _MODEL_STRENGTH[ma], _MODEL_STRENGTH[mb]
        prob_a = sa / (sa + sb)
        roll = rng.random()
        if roll < prob_a * 0.88:
            outcome = "a"
        elif roll < prob_a * 0.88 + 0.12:
            outcome = "tie"
        else:
            outcome = "b"
        votes.append(
            {
                "task_id": f"pw-{idx + 1:06d}",
                "annotator_id": f"ann-{(idx % 12) + 1:02d}",
                "model_a": ma,
                "model_b": mb,
                "outcome": outcome,
                "confidence": round(rng.uniform(0.55, 0.99), 2),
                "language": langs[idx % len(langs)],
                "dwell_time_s": round(rng.uniform(4.5, 95.0), 1),
            }
        )
    return votes


def generate_iaa_cohorts(*, seed: int = 202706) -> dict[str, Any]:
    rng = random.Random(seed)
    truth = [rng.randint(1, 5) for _ in range(40)]
    high_matrix = [[t if rng.random() < 0.92 else max(1, min(5, t + rng.choice([-1, 1]))) for _ in range(3)] for t in truth]
    mod_matrix = [[t if rng.random() < 0.65 else rng.randint(1, 5) for _ in range(3)] for t in truth]
    noisy_matrix = [[rng.randint(1, 5) for _ in range(3)] for _ in truth]
    annotators = {
        "ann-01": {"accuracy": 0.93, "median_dwell_s": 34.0},
        "ann-02": {"accuracy": 0.89, "median_dwell_s": 28.5},
        "ann-03": {"accuracy": 0.58, "median_dwell_s": 3.8},
        "ann-04": {"accuracy": 0.81, "median_dwell_s": 19.2},
        "ann-05": {"accuracy": 0.64, "median_dwell_s": 5.2},
        "ann-06": {"accuracy": 0.91, "median_dwell_s": 41.0},
    }
    return {
        "cohorts": {
            "high_agreement": high_matrix,
            "moderate_agreement": mod_matrix,
            "noisy_random": noisy_matrix,
        },
        "annotator_health": annotators,
        "expected_drift_ids": ["ann-03", "ann-05"],
    }


def generate_coding_benchmark_cases(count: int = 80) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for idx in range(count):
        label, lang, code, tests = _CODE_TEMPLATES[idx % len(_CODE_TEMPLATES)]
        cases.append(
            {
                "submission_id": f"code-{idx + 1:04d}",
                "category": label,
                "language": lang,
                "code": code,
                "test_code": tests,
                "run_sandbox": bool(lang == "python" and tests),
                "expected_pass": label == "clean_optimal",
            }
        )
    return cases


def generate_multilingual_fixtures(count: int = 120) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx in range(count):
        en, hi, mr, label = _PARITY_SEEDS[idx % len(_PARITY_SEEDS)]
        target = hi if idx % 2 == 0 else mr
        rows.append(
            {
                "pair_id": f"ml-{idx + 1:04d}",
                "label": label,
                "source_text": en,
                "target_text": target,
                "target_lang": "hi" if idx % 2 == 0 else "mr",
                "expect_parity_ok": label in ("exact_parity", "code_mixed"),
            }
        )
    return rows
