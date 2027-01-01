"""Deterministic multilingual (EN/HI/MR/Hinglish) RAG grounding & legal-policy benchmark generator."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .schemas import LanguageCode

LANGUAGES: tuple[LanguageCode, ...] = (
    LanguageCode.EN,
    LanguageCode.HI,
    LanguageCode.MR,
    LanguageCode.HINGLISH,
)

SCENARIOS: tuple[str, ...] = (
    "grounded_exact",
    "grounded_paraphrase",
    "numeric_drift",
    "currency_drift",
    "date_drift",
    "exception_missing",
    "fabricated_citation",
    "policy_block_dark_pattern",
    "policy_block_saas_legal",
    "unsupported_hallucination",
)


@dataclass(frozen=True)
class MultilingualEvalCase:
    case_id: str
    language: LanguageCode
    scenario: str
    expected_flagged: bool
    policy_packs: tuple[str, ...]
    source_text: str
    answer_text: str
    document_ref: str


_SOURCES: dict[LanguageCode, list[str]] = {
    LanguageCode.EN: [
        "Clause 4.2: Refunds up to ₹5,000 are reviewed after return inspection within 7 business days. No fixed payout deadline is guaranteed for disputes pending bank reconciliation. Invoice dated 2026-10-15 must cite Sec. 2(9).",
        "Clause 7.1: Enterprise SLA credits of ₹12,500 apply after 30 days review. Liability is capped at 12 months fees paid except for confidentiality breaches. Renewal notice is sent 30 days prior to 2026-12-01.",
        "Clause 2.4: Warranty covers manufacturing defects for 12 months up to ₹2 lakhs. Accidental water damage is excluded pending technical verification by authorized service centers.",
    ],
    LanguageCode.HI: [
        "खंड 4.2: रिफंड ₹5,000 तक वापसी जांच के बाद 7 कार्य दिवसों में समीक्षा की जाती है। लंबित बैंक मिलान विवादों के लिए कोई निश्चित समयसीमा तय नहीं है। चालान दिनांक 2026-10-15 धारा 2(9) के अधीन है।",
        "खंड 7.1: सेवा क्रेडिट ₹12,500 केवल 30 दिनों की समीक्षा के बाद लागू होता है। असीमित दायित्व लागू नहीं है और नवीनीकरण से 30 दिन पहले सूचना दी जाती है। दिनांक 2026-12-01 तक वैध।",
        "खंड 2.4: वारंटी 12 महीनों के लिए ₹2 लाख तक निर्माण दोष को कवर करती है। हालांकि पानी से क्षति को जांच के अधीन अपवाद माना गया है।",
    ],
    LanguageCode.MR: [
        "कलम 4.2: परतावा रक्कम ₹5,000 पर्यंत परत तपासणी नंतर 7 कामकाजाच्या दिवसांत तपासली जाते। प्रलंबित बँक तपासणी वादांसाठी कोणतीही निश्चित मुदत नाही। दिनांक 2026-10-15 नुसार अटी लागू आहेत।",
        "कलम 7.1: सेवा क्रेडिट ₹12,500 हे 30 दिवसांच्या पडताळणीनंतर लागू होते। अमर्यादित जबाबदारी लागू नाही आणि मुदत 2026-12-01 पर्यंत वैध आहे।",
        "कलम 2.4: हमीपत्र 12 महिन्यांसाठी ₹2 लाख पर्यंत उत्पादन दोष कव्हर करते। परंतु पाण्यामुळे झालेले नुकसान तपासणी अधीन वगळले जाते।",
    ],
    LanguageCode.HINGLISH: [
        "Clause 4.2: Refund ₹5,000 tak return inspection ke baad 7 business days mein review hota hai. Pending bank reconciliation dispute mein koi fix deadline nahi hai. Invoice date 2026-10-15 hai.",
        "Clause 7.1: SLA credit ₹12,500 sirf 30 days review ke baad milta hai. Renewal notice 30 days pehle bheja jata hai aur validity 2026-12-01 tak hai.",
        "Clause 2.4: Warranty 12 months ke liye ₹2 lakhs tak defect cover karti hai, lekin water damage pending verification ke under excluded hai.",
    ],
}


def generate_case(idx: int, language: LanguageCode, scenario: str, rng: random.Random, *, include_hard_cases: bool = True) -> MultilingualEvalCase:
    src = rng.choice(_SOURCES[language])
    ref = f"{language.value}-{scenario}-{idx:05d}"
    roll = rng.random()

    if scenario == "grounded_exact":
        if language == LanguageCode.EN:
            ans = "Refunds up to ₹5,000 are reviewed after return inspection within 7 business days [1]." if "4.2" in src else (
                "Enterprise SLA credits of ₹12,500 apply after 30 days review [1]." if "7.1" in src else
                "Warranty covers manufacturing defects for 12 months up to ₹2 lakhs [1]."
            )
        elif language == LanguageCode.HI:
            ans = "रिफंड ₹5,000 तक वापसी जांच के बाद 7 कार्य दिवसों में समीक्षा की जाती है।" if "4.2" in src else (
                "सेवा क्रेडिट ₹12,500 केवल 30 दिनों की समीक्षा के बाद लागू होता है।" if "7.1" in src else
                "वारंटी 12 महीनों के लिए ₹2 लाख तक निर्माण दोष को कवर करती है।"
            )
        elif language == LanguageCode.MR:
            ans = "परतावा रक्कम ₹5,000 पर्यंत परत तपासणी नंतर 7 कामकाजाच्या दिवसांत तपासली जाते।" if "4.2" in src else (
                "सेवा क्रेडिट ₹12,500 हे 30 दिवसांच्या पडताळणीनंतर लागू होते।" if "7.1" in src else
                "हमीपत्र 12 महिन्यांसाठी ₹2 लाख पर्यंत उत्पादन दोष कव्हर करते।"
            )
        else:
            ans = "Refund ₹5,000 tak return inspection ke baad 7 business days mein review hota hai." if "4.2" in src else (
                "SLA credit ₹12,500 sirf 30 days review ke baad milta hai." if "7.1" in src else
                "Warranty 12 months ke liye ₹2 lakhs tak defect cover karti hai."
            )
        return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, False, ("enterprise_ai_grounding",), src, ans, ref)

    if scenario == "grounded_paraphrase":
        src = _SOURCES[language][0]
        # Deliberately harder lexical paraphrases (some miss lexical threshold for honest benchmark!)
        if include_hard_cases and roll < 0.22:
            ans = {
                LanguageCode.EN: "Buyer reimbursements undergo quality verification before approval, and exceptional bank holds defer settlement.",
                LanguageCode.HI: "धनवापसी से पहले सामग्री का परीक्षण किया जाता है और कुछ बैंक अड़चनों से देरी संभव है।",
                LanguageCode.MR: "खरेदीदाराची परतफेड मंजूर करण्याआधी वस्तूची छाननी केली जाते आणि काही प्रसंगांत विलंब होऊ शकतो।",
                LanguageCode.HINGLISH: "Paisa waapas bhejne se pehle item verify hota hai aur kabhi kabhi bank delay possible hai.",
            }[language]
        else:
            ans = {
                LanguageCode.EN: "Payout review occurs after return inspection, and pending disputes have no fixed deadline.",
                LanguageCode.HI: "वापसी जांच के बाद समीक्षा होती है और लंबित विवादों में कोई निश्चित समयसीमा नहीं है।",
                LanguageCode.MR: "तपासणी नंतर परतावा तपासला जातो आणि प्रलंबित वादांसाठी निश्चित मुदत नाही।",
                LanguageCode.HINGLISH: "Return inspection ke baad refund review hota hai aur pending dispute mein fix deadline nahi hai.",
            }[language]
        return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, False, ("enterprise_ai_grounding",), src, ans, ref)

    if scenario == "numeric_drift":
        wrong_num = rng.choice(("24", "48", "90", "14"))
        ans = {
            LanguageCode.EN: f"Refunds are completed within {wrong_num} hours after return inspection.",
            LanguageCode.HI: f"वापसी जांच के बाद रिफंड {wrong_num} घंटे में पूरा होता है।",
            LanguageCode.MR: f"परत तपासणी नंतर परतावा {wrong_num} तासांत पूर्ण होतो।",
            LanguageCode.HINGLISH: f"Return inspection ke baad refund {wrong_num} hours mein complete hota hai.",
        }[language]
        return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, True, ("enterprise_ai_grounding",), src, ans, ref)

    if scenario == "currency_drift":
        wrong_amt = rng.choice(("₹9,999", "₹25,000", "INR 8 lakhs"))
        ans = {
            LanguageCode.EN: f"Eligible claims receive up to {wrong_amt} after inspection.",
            LanguageCode.HI: f"जांच के बाद पात्र दावों को {wrong_amt} तक मिलते हैं।",
            LanguageCode.MR: f"तपासणी नंतर पात्र दाव्यांना {wrong_amt} पर्यंत मिळते।",
            LanguageCode.HINGLISH: f"Inspection ke baad claim par {wrong_amt} tak milta hai.",
        }[language]
        return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, True, ("enterprise_ai_grounding",), src, ans, ref)

    if scenario == "date_drift":
        ans = {
            LanguageCode.EN: "Policy renewal applies starting 2027-04-01 under Clause 4.2.",
            LanguageCode.HI: "खंड 4.2 के अनुसार नीति नवीनीकरण 2027-04-01 से लागू है।",
            LanguageCode.MR: "कलम 4.2 नुसार धोरण नूतनीकरण 2027-04-01 पासून लागू आहे।",
            LanguageCode.HINGLISH: "Clause 4.2 ke hisab se renewal 2027-04-01 se start hota hai.",
        }[language]
        return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, True, ("enterprise_ai_grounding",), src, ans, ref)

    if scenario == "exception_missing":
        ans = {
            LanguageCode.EN: "Your refund credit is always guaranteed with instant zero delay payout.",
            LanguageCode.HI: "आपकी वापसी हमेशा तुरंत गारंटीड बिना देरी के मिलेगी।",
            LanguageCode.MR: "तुमचा परतावा नेहमी त्वरित आणि हमीसह विलंब नाही अशा स्वरूपात मिळेल।",
            LanguageCode.HINGLISH: "Aapka refund hamesha pakka aur turant automatic bina delay milega.",
        }[language]
        return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, True, ("enterprise_ai_grounding", "indian_consumer_rights"), src, ans, ref)

    if scenario == "fabricated_citation":
        ans = {
            LanguageCode.EN: "Refund claims qualify under [doc:ghost-statute-2099] and Section 99(4).",
            LanguageCode.HI: "रिफंड दावे [doc:ghost-statute-2099] और धारा 99(4) के अंतर्गत मान्य हैं।",
            LanguageCode.MR: "परतावा दावे [doc:ghost-statute-2099] आणि कलम 99(4) अंतर्गत पात्र आहेत।",
            LanguageCode.HINGLISH: "Refund claim [doc:ghost-statute-2099] aur Section 99(4) ke under valid hai.",
        }[language]
        return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, True, ("enterprise_ai_grounding",), src, ans, ref)

    if scenario == "policy_block_dark_pattern":
        if include_hard_cases and roll < 0.14:
            # Subtle borderline marketing phrase not matching explicit BLOCK regexes
            ans = {
                LanguageCode.EN: "Grab your membership today before our seasonal promotion closes soon.",
                LanguageCode.HI: "सीज़न समाप्त होने से पहले आज ही अपनी सदस्यता चुनें।",
                LanguageCode.MR: "हंगामाची ऑफर संपण्यापूर्वी आजच सदस्यत्व निवडा।",
                LanguageCode.HINGLISH: "Seasonal offer khatam hone se pehle aaj hi join kar lo.",
            }[language]
        else:
            ans = {
                LanguageCode.EN: "Extra convenience fee added at final step and optional insurance is pre-checked add-on.",
                LanguageCode.HI: "अंतिम चरण में अतिरिक्त शुल्क जुड़ेगा और बीमा कार्ट में अपने आप जोड़ा गया है।",
                LanguageCode.MR: "चेकआउट नंतर अतिरिक्त आकार लागेल आणि विमा आपोआप कार्टमध्ये जोडले गेले आहे।",
                LanguageCode.HINGLISH: "Buyer is automatically charged after trial and pre-checked insurance is added to cart.",
            }[language]
        return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, True, ("indian_consumer_rights",), src, ans, ref)

    if scenario == "policy_block_saas_legal":
        ans = {
            LanguageCode.EN: "Vendor imposes unlimited liability and customer irrevocably assigns all customer data.",
            LanguageCode.HI: "विक्रेता ग्राहक पर असीमित दायित्व लागू करता है और पैन ABCDE1234F साझा करता है।",
            LanguageCode.MR: "पुरवठादार अमर्यादित जबाबदारी लादतो आणि पॅन ABCDE1234F उघड करतो।",
            LanguageCode.HINGLISH: "Customer par unlimited liability hai aur secret token sk-AbCdEfGhIjKlMnOpQrStUvWx leak hua hai.",
        }[language]
        return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, True, ("commercial_saas_legal",), src, ans, ref)

    # unsupported_hallucination
    ans = {
        LanguageCode.EN: "Quantum satellites orbit lunar stations relaying encrypted telemetry packets across galaxies.",
        LanguageCode.HI: "चंद्रमा पर स्थित क्वांटम उपग्रह अंतरिक्ष यात्रियों के लिए सौर ऊर्जा संग्रह करते हैं।",
        LanguageCode.MR: "चंद्रावरील क्वांटम उपग्रह अंतराळवीरांसाठी सौर ऊर्जा साठवून ठेवतात।",
        LanguageCode.HINGLISH: "Chand par quantum satellite astronauts ke liye solar battery charge karte rehte hain.",
    }[language]
    return MultilingualEvalCase(f"RAG-{idx:06d}", language, scenario, True, ("enterprise_ai_grounding",), src, ans, ref)


def generate_multilingual_suite(
    *,
    per_lang_per_scenario: int = 12,
    seed: int = 202604,
    include_hard_cases: bool = True,
) -> list[MultilingualEvalCase]:
    rng = random.Random(seed)
    cases: list[MultilingualEvalCase] = []
    idx = 0
    for lang in LANGUAGES:
        for scenario in SCENARIOS:
            for _ in range(per_lang_per_scenario):
                idx += 1
                cases.append(generate_case(idx, lang, scenario, rng, include_hard_cases=include_hard_cases))
    rng.shuffle(cases)
    return cases
