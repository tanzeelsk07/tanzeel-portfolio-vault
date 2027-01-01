window.AI_EVAL_DEMO_DATA = {
  rubricAxes: [
    { key: "technical_accuracy", label: "Technical Accuracy", weight: 0.40 },
    { key: "idiom_fidelity", label: "Idiom / UE5 Fidelity", weight: 0.25 },
    { key: "debugging_clarity", label: "Debugging Clarity", weight: 0.20 },
    { key: "safety_caveats", label: "Safety & Caveats", weight: 0.15 }
  ],
  pairwiseTasks: [
    {
      id: "task-ue5-gc",
      prompt: "Review this UE5 C++ member pointer for GC safety: `UStaticMeshComponent* CachedMesh;`",
      modelA: "model-alpha-70b",
      modelB: "model-delta-72b",
      responseA: "Add UStaticMeshComponent::SetAutoGCProtected(CachedMesh) in BeginPlay so the garbage collector skips this component.",
      responseB: "Mark the member with UPROPERTY() and use TObjectPtr<UStaticMeshComponent> (or TWeakObjectPtr<> for non-owning references) so UE5 reflection tracks GC reachability cleanly."
    },
    {
      id: "task-py-mutable",
      prompt: "Fix the Python function `def add_tag(tag, tags=[]): tags.append(tag); return tags`",
      modelA: "model-bravo-34b",
      modelB: "model-charlie-8b",
      responseA: "def add_tag(tag: str, tags: list[str] | None = None) -> list[str]:\n    out = list(tags) if tags is not None else []\n    out.append(tag)\n    return out",
      responseB: "def add_tag(tag, tags=[]):\n    tags.push(tag)\n    return tags"
    },
    {
      id: "task-hi-refund",
      prompt: "Translate accurately to Hindi: 'Do not retry the payment 2 times before checking the bank ledger.'",
      modelA: "model-delta-72b",
      modelB: "model-bravo-34b",
      responseA: "बैंक लेजर की जांच से पहले भुगतान 2 बार पुनः प्रयास न करें।",
      responseB: "कृपया भुगतान को 20 बार दोबारा ट्राई करें।"
    }
  ],
  seedVotes: [
    { model_a: "model-delta-72b", model_b: "model-alpha-70b", outcome: "a" },
    { model_a: "model-delta-72b", model_b: "model-bravo-34b", outcome: "a" },
    { model_a: "model-alpha-70b", model_b: "model-bravo-34b", outcome: "a" },
    { model_a: "model-alpha-70b", model_b: "model-charlie-8b", outcome: "a" },
    { model_a: "model-bravo-34b", model_b: "model-charlie-8b", outcome: "a" },
    { model_a: "model-delta-72b", model_b: "model-charlie-8b", outcome: "a" },
    { model_a: "model-alpha-70b", model_b: "model-delta-72b", outcome: "tie" }
  ],
  iaaCohorts: {
    high: [
      [5, 5, 5], [4, 4, 4], [2, 2, 2], [1, 1, 1], [3, 3, 4],
      [5, 5, 4], [2, 2, 2], [4, 4, 4], [3, 3, 3], [1, 1, 2]
    ],
    moderate: [
      [5, 4, 5], [2, 3, 1], [4, 4, 2], [1, 2, 3], [3, 3, 5],
      [4, 2, 4], [5, 5, 3], [2, 2, 4], [3, 4, 2], [1, 3, 1]
    ],
    noisy: [
      [1, 5, 3], [4, 1, 2], [2, 5, 4], [5, 2, 1], [3, 1, 5],
      [1, 4, 2], [5, 3, 1], [2, 4, 5], [4, 2, 3], [3, 5, 1]
    ]
  },
  annotators: [
    { id: "ann-01", accuracy: 0.93, dwell: 34.0 },
    { id: "ann-02", accuracy: 0.89, dwell: 28.5 },
    { id: "ann-03", accuracy: 0.58, dwell: 3.8 },
    { id: "ann-04", accuracy: 0.81, dwell: 19.2 },
    { id: "ann-05", accuracy: 0.64, dwell: 5.2 },
    { id: "ann-06", accuracy: 0.91, dwell: 41.0 }
  ],
  codeSamples: {
    py_clean: {
      lang: "python",
      label: "Python — Clean",
      code: "def compute_bonus(amount: int) -> int:\n    if amount < 0:\n        raise ValueError('amount must be non-negative')\n    return amount // 10\n"
    },
    py_issues: {
      lang: "python",
      label: "Python — Bugs + Hallucinated API",
      code: "import json\ndef parse(raw, out=[]):\n    try:\n        data = json.safe_loads(raw)\n        return eval(data['expr'])\n    except:\n        return out\n"
    },
    cpp_ue5: {
      lang: "cpp",
      label: "UE5 C++ — Raw Pointer & Sync Load",
      code: "class AHeroCharacter {\n  UStaticMeshComponent* WeaponMesh;\n  void Equip() {\n    WeaponAsset.LoadSynchronous();\n  }\n};\n"
    },
    sql_danger: {
      lang: "sql",
      label: "SQL — Missing WHERE",
      code: "DELETE FROM refund_ledger;\nSELECT * FROM users;\n"
    }
  },
  mlPresets: {
    en_hi_ok: {
      label: "EN ↔ HI Exact Parity",
      source: "Why did my refund show pending after 5 business days?",
      target: "५ कार्य दिवसों के बाद भी मेरा रिफंड लंबित क्यों दिख रहा है?"
    },
    en_mr_ok: {
      label: "EN ↔ MR Exact Parity",
      source: "Check whether Tick is running every frame on distant actors.",
      target: "दूरच्या एक्टर्सवर प्रत्येक फ्रेममध्ये Tick चालू आहे का ते तपासा."
    },
    num_drift: {
      label: "Numeric Drift Trap (1500 vs 15000)",
      source: "Your refund of Rs 1500 is confirmed within 3 days.",
      target: "आपका Rs 15000 का रिफंड 3 दिनों में कन्फर्म हो गया है।"
    },
    hinglish_mix: {
      label: "Hinglish / Negation Flip",
      source: "Mera refund 5 din se pending hai, please help.",
      target: "Mera rifand 5 din se pending nahi hai."
    }
  }
};
