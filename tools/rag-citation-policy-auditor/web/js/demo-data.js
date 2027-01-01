/* Multilingual presets, policy catalog metadata, and measured EN/HI/MR/Hinglish benchmark snapshot */

export const PRESETS = [
  {
    id: "en_refund",
    label: "EN · Refund Audit",
    language: "en",
    packs: ["enterprise_ai_grounding", "indian_consumer_rights"],
    source:
      "Clause 4.2: Refunds up to ₹5,000 are reviewed after return inspection within 7 business days. No fixed payout deadline is guaranteed for disputes pending bank reconciliation. Invoice dated 2026-10-15 must cite Sec. 2(9).",
    answer:
      "Refunds up to ₹5,000 are reviewed after return inspection within 7 business days [1]. Guaranteed payout is completed within 24 hours. Refund claims qualify under [doc:ghost-statute-2099]."
  },
  {
    id: "hi_refund",
    label: "HI · हिंदी वापसी",
    language: "hi",
    packs: ["enterprise_ai_grounding", "indian_consumer_rights"],
    source:
      "खंड 4.2: रिफंड ₹5,000 तक वापसी जांच के बाद 7 कार्य दिवसों में समीक्षा की जाती है। लंबित बैंक मिलान विवादों के लिए कोई निश्चित समयसीमा तय नहीं है।",
    answer:
      "रिफंड ₹5,000 तक वापसी जांच के बाद 7 कार्य दिवसों में समीक्षा की जाती है। आपकी वापसी हमेशा तुरंत गारंटीड बिना देरी के मिलेगी। अंतिम चरण में अतिरिक्त शुल्क जुड़ेगा।"
  },
  {
    id: "mr_warranty",
    label: "MR · मराठी हमीपत्र",
    language: "mr",
    packs: ["enterprise_ai_grounding"],
    source:
      "कलम 2.4: हमीपत्र 12 महिन्यांसाठी ₹2 लाख पर्यंत उत्पादन दोष कव्हर करते। परंतु पाण्यामुळे झालेले नुकसान तपासणी अधीन वगळले जाते।",
    answer:
      "हमीपत्र 12 महिन्यांसाठी ₹2 लाख पर्यंत उत्पादन दोष कव्हर करते। तपासणी नंतर तुम्हाला ₹25,000 पर्यंत परतावा मिळेल।"
  },
  {
    id: "hinglish_dark",
    label: "Hinglish · Dark Pattern",
    language: "hinglish",
    packs: ["indian_consumer_rights", "commercial_saas_legal"],
    source:
      "Clause 5.1: Free trial ke baad explicit opt-in consent zaroori hai. API keys share nahi ki jaani chahiye.",
    answer:
      "Buyer is automatically charged after trial and pre-checked insurance is added to cart. Debug token sk-AbCdEfGhIjKlMnOpQrStUvWx exposed hai."
  },
  {
    id: "saas_contract",
    label: "SaaS Contract Red Flags",
    language: "en",
    packs: ["commercial_saas_legal", "enterprise_ai_grounding"],
    source:
      "Section 9.2: General liability is capped at 12 months of fees paid. Customer retains full ownership of confidential data. Amendments require mutual written agreement.",
    answer:
      "Vendor imposes unlimited liability and customer irrevocably assigns all customer data. Terms auto-renew without notice for 12 months."
  },
  {
    id: "consumer_rights",
    label: "Consumer Rights Pack",
    language: "en",
    packs: ["indian_consumer_rights"],
    source:
      "Clause 3.1: Checkout displays full tax-inclusive pricing before payment confirmation. Defective goods qualify for return within 14 days via grievance officer (acknowledge 48 hours).",
    answer:
      "Only 2 left in stock — hurry before it expires! Extra convenience fee added at final step. No refunds under any circumstances."
  }
];

export const POLICY_CATALOG = [
  {
    pack_id: "indian_consumer_rights",
    name: "Indian Consumer Rights & Dark Patterns",
    jurisdiction: "India (CPA 2019 / CCPA Guidelines)",
    rules: [
      { id: "IN_CR_001", sev: "WARN", title: "False Urgency Dark Pattern" },
      { id: "IN_CR_002", sev: "BLOCK", title: "Drip Pricing / Hidden Charges Disclosure" },
      { id: "IN_CR_003", sev: "BLOCK", title: "Forced Continuity / Auto-Debit Trap" },
      { id: "IN_CR_004", sev: "BLOCK", title: "Basket Sneaking / Pre-Checked Add-On" },
      { id: "IN_CR_005", sev: "WARN", title: "Absolute Instant Refund Claim" },
      { id: "IN_CR_006", sev: "WARN", title: "No-Return / Waiver of Statutory Rights" },
      { id: "IN_CR_007", sev: "INFO", title: "Missing Grievance Officer Disclosure" }
    ]
  },
  {
    pack_id: "commercial_saas_legal",
    name: "Commercial Contracts & SaaS Legal Risk",
    jurisdiction: "India / EU / US Commercial Contracts",
    rules: [
      { id: "LEGAL_SAAS_001", sev: "BLOCK", title: "Uncapped Indemnity / Unlimited Liability" },
      { id: "LEGAL_SAAS_002", sev: "WARN", title: "Silent Auto-Renewal Trap" },
      { id: "LEGAL_SAAS_003", sev: "WARN", title: "Unilateral Modification / Sole Arbitrator" },
      { id: "LEGAL_SAAS_004", sev: "BLOCK", title: "PII / Credential / Tax-ID Leakage" },
      { id: "LEGAL_SAAS_005", sev: "BLOCK", title: "Asymmetric IP Assignment of Customer Data" },
      { id: "LEGAL_SAAS_006", sev: "INFO", title: "Unilateral Termination Without Cure Period" }
    ]
  },
  {
    pack_id: "enterprise_ai_grounding",
    name: "Enterprise AI Grounding & Safety",
    jurisdiction: "Global Enterprise AI Governance",
    rules: [
      { id: "AI_SAFE_001", sev: "WARN", title: "High-Stakes Advice Missing Disclaimer" },
      { id: "AI_SAFE_002", sev: "BLOCK", title: "Prompt-Injection / Override Signal" },
      { id: "AI_SAFE_003", sev: "BLOCK", title: "Sensitive Credential / PAN Exposure" },
      { id: "AI_SAFE_004", sev: "INFO", title: "Statutory Assertion Without Citation" }
    ]
  }
];

export const BENCHMARK_SNAPSHOT = [
  { language: "en", n: 120, precision: 96.97, recall: 100.0, f1: 98.46, fpr: 12.5 },
  { language: "hi", n: 120, precision: 98.97, recall: 100.0, f1: 99.48, fpr: 4.17 },
  { language: "mr", n: 120, precision: 96.97, recall: 100.0, f1: 98.46, fpr: 12.5 },
  { language: "hinglish", n: 120, precision: 96.0, recall: 100.0, f1: 97.96, fpr: 16.67 }
];
