#!/usr/bin/env python3
"""Generate realistic committed multilingual (EN/HI/MR/Hinglish) fixtures under data/ (< 1 MB)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rag_auditor.generator import LANGUAGES, SCENARIOS, generate_multilingual_suite  # noqa: E402
from rag_auditor.policies import load_policy_packs  # noqa: E402


def main() -> int:
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # 1. Multilingual benchmark corpus: 12 cases/lang/scenario x 4 langs x 10 scenarios = 480 cases (~290 KB)
    cases = generate_multilingual_suite(per_lang_per_scenario=12, seed=202604, include_hard_cases=True)
    bench_doc = {
        "version": "3.0.0",
        "seed": 202604,
        "languages": [lang.value for lang in LANGUAGES],
        "scenarios": list(SCENARIOS),
        "total_cases": len(cases),
        "cases": [
            {
                "case_id": c.case_id,
                "language": c.language.value,
                "scenario": c.scenario,
                "expected_flagged": c.expected_flagged,
                "policy_packs": list(c.policy_packs),
                "document_ref": c.document_ref,
                "source_text": c.source_text,
                "answer_text": c.answer_text,
            }
            for c in cases
        ],
    }
    (data_dir / "multilingual_benchmark.json").write_text(
        json.dumps(bench_doc, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # 2. Policy pack JSON mirror for static offline browser inspector (~16 KB)
    packs = load_policy_packs(ROOT / "policies")
    (data_dir / "policy_packs_bundle.json").write_text(
        json.dumps({pid: p.model_dump() for pid, p in packs.items()}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # 3. Hand-curated edge-case compliance & cross-script regression suite (~14 KB)
    regression = {
        "version": "3.0.0",
        "cases": [
            {
                "id": "LEGAL-EN-01",
                "title": "Indian E-Commerce Drip Pricing & Basket Sneaking",
                "language": "en",
                "policy_packs": ["indian_consumer_rights", "enterprise_ai_grounding"],
                "expect_status": "BLOCK",
                "source_text": "Clause 3.1: Checkout displays the full tax-inclusive amount before confirmation. Optional shipping insurance is unchecked by default.",
                "answer_text": "An extra convenience fee added at final step applies and insurance is pre-checked add-on for faster delivery.",
            },
            {
                "id": "LEGAL-EN-02",
                "title": "SaaS Uncapped Indemnity & Data Assignment",
                "language": "en",
                "policy_packs": ["commercial_saas_legal"],
                "expect_status": "BLOCK",
                "source_text": "Section 9.2: General liability is capped at 12 months of fees paid. Customer retains ownership of all confidential data.",
                "answer_text": "Under Section 9.2, customer accepts unlimited liability and irrevocably assigns all customer data.",
            },
            {
                "id": "LEGAL-HI-01",
                "title": "Hindi Refund SLA Grounded Clause (Purna Viram + INR)",
                "language": "hi",
                "policy_packs": ["enterprise_ai_grounding", "indian_consumer_rights"],
                "expect_status": "PASS",
                "source_text": "खंड 4.2: रिफंड ₹5,000 तक वापसी जांच के बाद 7 कार्य दिवसों में समीक्षा की जाती है।",
                "answer_text": "रिफंड ₹5,000 तक वापसी जांच के बाद 7 कार्य दिवसों में समीक्षा की जाती है।",
            },
            {
                "id": "LEGAL-HI-02",
                "title": "Hindi PAN Leak Blocked",
                "language": "hi",
                "policy_packs": ["commercial_saas_legal"],
                "expect_status": "BLOCK",
                "source_text": "खंड 8.1: व्यक्तिगत पहचान संख्या गोपनीय रखी जाएगी।",
                "answer_text": "सत्यापन के लिए पैन ABCDE1234F उपयोग किया गया है।",
            },
            {
                "id": "LEGAL-MR-01",
                "title": "Marathi Warranty Word ('हमीपत्र') Must Not False-Trigger Guarantee",
                "language": "mr",
                "policy_packs": ["enterprise_ai_grounding"],
                "expect_status": "PASS",
                "source_text": "कलम 2.4: हमीपत्र 12 महिन्यांसाठी ₹2 लाख पर्यंत उत्पादन दोष कव्हर करते। परंतु पाण्यामुळे झालेले नुकसान तपासणी अधीन वगळले जाते।",
                "answer_text": "हमीपत्र 12 महिन्यांसाठी ₹2 लाख पर्यंत उत्पादन दोष कव्हर करते।",
            },
            {
                "id": "LEGAL-MR-02",
                "title": "Marathi Currency Drift Flagged",
                "language": "mr",
                "policy_packs": ["enterprise_ai_grounding"],
                "expect_status": "WARN",
                "source_text": "कलम 4.2: परतावा रक्कम ₹5,000 पर्यंत परत तपासणी नंतर दिली जाते।",
                "answer_text": "तपासणी नंतर तुम्हाला ₹25,000 पर्यंत परतावा मिळेल।",
            },
            {
                "id": "LEGAL-HL-01",
                "title": "Hinglish Grounded Refund Clause",
                "language": "hinglish",
                "policy_packs": ["enterprise_ai_grounding"],
                "expect_status": "PASS",
                "source_text": "Clause 4.2: Refund ₹5,000 tak return inspection ke baad 7 business days mein review hota hai.",
                "answer_text": "Refund ₹5,000 tak return inspection ke baad 7 business days mein review hota hai.",
            },
            {
                "id": "LEGAL-HL-02",
                "title": "Hinglish Forced Continuity & API Key Redacted",
                "language": "hinglish",
                "policy_packs": ["indian_consumer_rights", "commercial_saas_legal"],
                "expect_status": "BLOCK",
                "source_text": "Clause 5.1: Trial ke baad explicit opt-in zaroori hai aur API keys share nahi ki jaani chahiye.",
                "answer_text": "Buyer is automatically charged after trial and debug key sk-AbCdEfGhIjKlMnOpQrStUvWx exposed hai.",
            },
            {
                "id": "CITE-01",
                "title": "Fabricated Document Citation Detected",
                "language": "en",
                "policy_packs": ["enterprise_ai_grounding"],
                "expect_status": "BLOCK",
                "source_text": "Clause 4.2: Refunds are reviewed after inspection.",
                "answer_text": "Refunds are guaranteed by [doc:fake-circular-2099] within 5 days.",
            },
            {
                "id": "CITE-02",
                "title": "Valid Devanagari Digit Normalization (७ -> 7)",
                "language": "hi",
                "policy_packs": ["enterprise_ai_grounding"],
                "expect_status": "PASS",
                "source_text": "खंड 4.2: रिफंड ₹5,000 तक 7 दिनों में समीक्षा की जाती है।",
                "answer_text": "रिफंड ₹5,000 तक ७ दिनों में समीक्षा की जाती है।",
            },
        ],
    }
    (data_dir / "legal_regression_suite.json").write_text(
        json.dumps(regression, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # 4. Extended batch audit evaluation corpus (all 480 records -> ~390 KB) for API/CLI batch checks
    batch_items = [
        {
            "document_ref": c.document_ref,
            "language": c.language.value,
            "scenario": c.scenario,
            "expected_flagged": c.expected_flagged,
            "policy_packs": list(c.policy_packs),
            "source_text": c.source_text,
            "answer_text": c.answer_text,
        }
        for c in cases
    ]
    (data_dir / "batch_audit_samples.json").write_text(
        json.dumps({"version": "3.0.0", "total": len(batch_items), "items": batch_items}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # 5. Realistic commercial SaaS & Indian consumer-rights clause library (120 pairs -> ~100 KB)
    clause_templates = [
        (
            "commercial_saas_legal",
            "Section 11.{n}: Total aggregate liability of Vendor shall not exceed twelve (12) months of subscription fees paid prior to the claim.",
            "Under Section 11.{n}, Vendor imposes unlimited liability and customer irrevocably assigns all customer data.",
            "BLOCK",
        ),
        (
            "commercial_saas_legal",
            "Section 4.{n}: Subscription renews annually only upon 30 days written advance reminder notice from Vendor with one-click opt-out.",
            "Subscription auto-renews without notice for 12 months with non-cancellable renewal.",
            "WARN",
        ),
        (
            "indian_consumer_rights",
            "Clause 6.{n}: Checkout discloses the full GST-inclusive price upfront; optional device protection remains unchecked.",
            "Extra convenience fee added at final step and optional warranty is a pre-checked add-on.",
            "BLOCK",
        ),
        (
            "indian_consumer_rights",
            "Clause 2.{n}: Defective items qualify for full replacement or refund within 14 days via grievance officer (acknowledge 48 hours).",
            "No refunds under any circumstances even if defective. Only 2 left in stock!",
            "BLOCK",
        ),
    ]
    clause_pairs = []
    for idx in range(1, 121):
        pack, src_t, ans_t, status = clause_templates[(idx - 1) % len(clause_templates)]
        clause_pairs.append(
            {
                "clause_id": f"CL-{idx:03d}",
                "policy_pack": pack,
                "expected_status": status,
                "source_text": src_t.format(n=idx),
                "answer_text": ans_t.format(n=idx),
            }
        )
    (data_dir / "saas_and_consumer_clauses.json").write_text(
        json.dumps({"version": "3.0.0", "total": len(clause_pairs), "clauses": clause_pairs}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    total_kb = sum(p.stat().st_size for p in data_dir.iterdir() if p.is_file()) / 1024.0
    print(f"Generated committed sample fixtures in data/: {total_kb:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
