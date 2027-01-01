/* ==========================================================================
   data.js — Shaikh Tanzeel Hussain Portfolio Data
   PROFILE HISTORY (experiences, skills core, education, certifications,
   coursework, languages) sourced from attached Resume PDF.
   51 SHOWCASE DEMOS (ue-01..ux-15) & UE5 target-role mapping are ORIGINAL
   EXAMPLE / TEMPLATE SHOWCASE BUILDS clearly labeled as such.
   ========================================================================== */
window.PORTFOLIO_DATA = {
  candidate: {
    name: 'Shaikh Tanzeel Hussain',
    roleTitle: 'AI Trainer & Software Engineer · UE5 Showcase',
    roleSubtitle: 'Python · SQL · AI Evaluation · UI/UX Review · Plus 51 UE5 / UEFN / AI / UI Showcase Demos (Example)',
    location: 'Delhi, India',
    emailDisplay: 'shaikhtanzeel21@gmail.com',
    phoneDisplay: '+91 9905163853',
    githubNotice: 'GitHub not connected yet — connect GitHub to publish this repository live.',
  },

  domains: [
    {
      id: 'all',
      label: 'All Showcase Builds',
      shortLabel: 'ALL',
      count: 51,
      plate: '',
      desc: 'All 51 original standalone interactive showcase builds & local repo blueprints (Example).',
    },
    {
      id: 'ue',
      label: 'UE5 & C++ Systems',
      shortLabel: 'UE5 / C++',
      count: 12,
      plate: 'assets/ue5-citadel.jpg',
      desc: 'GAS prediction keys, GC safety, tick budgeting, input buffering, Niagara VFX, EQS & replication (Example Builds).',
    },
    {
      id: 'vs',
      label: 'UEFN & Verse',
      shortLabel: 'UEFN / VERSE',
      count: 12,
      plate: 'assets/uefn-island.jpg',
      desc: 'Structured concurrency, weak_map persistence, wave directors, Verse UI, memory budgets & boss phases (Example Builds).',
    },
    {
      id: 'ai',
      label: 'Agentic AI & Evals',
      shortLabel: 'AI EVALS',
      count: 12,
      plate: 'assets/ai-astrolabe.jpg',
      desc: 'Multi-agent reviewers, JSON self-healing, RLHF rubrics, API grounding, RAG verification & confusion matrices.',
    },
    {
      id: 'ux',
      label: 'UI/UX & Fantasy HUD',
      shortLabel: 'UI / UX',
      count: 15,
      plate: 'assets/ui-greatsword.jpg',
      desc: 'Combat HUDs, relic inspection, constellation skill trees, WCAG contrast, colorblind simulation & refund UX.',
    },
  ],

  roleFit: {
    scope: [
      { text: 'Apply software & game-dev engineering rigor to technical AI challenges', ref: 'Turing (120 challenges) + ue-01..03' },
      { text: 'Review, debug, test, and optimize code with reproducible suites', ref: 'pytest/Jest + ue-02, ue-04, ue-10' },
      { text: 'Work with interactive systems, UI reviews, and gameplay demos', ref: 'iMerit (180 screens) + ue-05, ue-07' },
      { text: 'Evaluate AI solutions, catch regressions, and write structured rubrics', ref: 'Turing (17 regressions) + ue-12, ai-06' },
      { text: 'Document technical decisions and edge-case reasoning clearly', ref: 'Surge AI (95 clauses) + repo.html' },
    ],
    required: [
      { text: 'Interactive prototypes & working technical showcase applications', ref: '51 standalone demos (Example Builds)' },
      { text: 'Programming & C++ / Python / SQL / TypeScript code-review fluency', ref: 'Resume PDF + ue-01, ue-03, ue-09' },
      { text: 'Systematic debugging, edge-case testing & performance budgeting', ref: 'Scale AI + ue-02, ue-08, ue-10' },
      { text: 'Structured workflows, event-driven patterns & UI evaluation', ref: 'iMerit + ue-04, ue-05, ue-07' },
      { text: 'Portfolio vault with browsable source blueprints & ZIP downloads', ref: '51 local repos (connect GitHub to push)' },
      { text: 'Clear technical communication (English, Hindi & Marathi)', ref: 'Appen (600 EN/HI queries) + resume.html' },
    ],
    preferred: [
      { text: 'Interactive experience loop & wave/territory design demos', ref: 'vs-03, vs-07, vs-10 (Example Builds)' },
      { text: 'UEFN / Fortnite Creative / Verse architectural showcase blueprints', ref: 'vs-01, vs-02, vs-05, vs-08 (Example)' },
      { text: 'Memory/network budgeting & regression-harness engineering', ref: 'ue-02, vs-06, ue-08, ai-06' },
      { text: 'Verified 3-year track record in AI training & code/UI evaluation', ref: 'Dec 2023 – Nov 2026 (36 mo, Resume)' },
    ],
  },

  proofs: [
    // ---- Domain A: UE5 & C++ (12) ----
    {
      id: 'ue-01', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'GAS Melee Combo & Prediction Key Audit',
      summary: 'Interactive C++ audit comparing missing FScopedPredictionWindow against server-validated ability activation with clean rollback cues.',
      metric: 'Example Build: 100% desync repro caught across 300ms RTT',
      tags: ['GAS', 'C++', 'PredictionKey', 'Server Auth'],
    },
    {
      id: 'ue-02', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'Tick-Budget & Frame-Time Profiler (16.6ms → 9.4ms)',
      summary: 'Interactive Game, Render, and RHI frame-bar visualizer toggling tick interval, Niagara culling, and Lumen probes to hit 60 FPS budgets.',
      metric: 'Example Build: 16.6ms → 9.4ms (-43% frame time)',
      tags: ['Profiling', '60 FPS', 'GameThread', 'RHI'],
    },
    {
      id: 'ue-03', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'TObjectPtr & GC Dangling Reference Fix',
      summary: 'Side-by-side UE5 garbage-collection lifecycle simulator comparing raw UObject* crashes with UPROPERTY TObjectPtr and TWeakObjectPtr guards.',
      metric: 'Example Build: 0 dangling-pointer crashes across 5 GC sweeps',
      tags: ['TObjectPtr', 'UPROPERTY', 'GC Safety', 'C++'],
    },
    {
      id: 'ue-04', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'Blueprint-to-C++ Event-Driven Refactor',
      summary: 'Visualizes replacing per-frame Event Tick Blueprint polling with FTimerHandle scheduling and dynamic multicast delegates in C++.',
      metric: 'Example Build: 1,200 → 14 checks/sec (-98.8% calls)',
      tags: ['Blueprints', 'Delegates', 'FTimerHandle', 'Refactor'],
    },
    {
      id: 'ue-05', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'Enhanced Input Combo Buffer & Coyote Time',
      summary: 'Frame-accurate playable millisecond queue testing attack buffering, recovery cancel windows, and ledge coyote-time responsiveness.',
      metric: 'Example Build: 150ms input buffer · 110ms coyote window',
      tags: ['Enhanced Input', 'Combat Feel', 'Queue', 'State'],
    },
    {
      id: 'ue-06', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'Niagara GPU Particle Lab & Overdraw Scalability',
      summary: 'Real-time particle shader canvas with Spawn Rate, Turbulence, Gravity, Velocity, Glow, and Color Ramp sliders plus draw-call telemetry.',
      metric: 'Example Build: 60 FPS target · live overdraw estimator',
      tags: ['Niagara', 'GPU VFX', 'HLSL', 'Overdraw'],
    },
    {
      id: 'ue-07', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'Behavior Tree + EQS Cover-Selection Evaluator',
      summary: 'Interactive top-down cover heatmap adjusting Threat Exposure, Distance, and Flank Angle weights to score candidate AI nodes.',
      metric: 'Example Build: 3-factor EQS rubric · real-time winner',
      tags: ['AI', 'Behavior Tree', 'EQS', 'Tactics'],
    },
    {
      id: 'ue-08', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'Multiplayer Replication: OnRep_ vs Reliable RPC Audit',
      summary: 'Bandwidth and RPC flood simulator comparing unreliable/reliable spam against condensed replicated state structs and OnRep notifications.',
      metric: 'Example Build: 42.4 KB/s → 3.1 KB/s per client (-93%)',
      tags: ['Replication', 'OnRep_', 'NetDriver', 'RPC'],
    },
    {
      id: 'ue-09', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'Async Asset Streaming (FStreamableManager) Hitch Remover',
      summary: 'Timeline frame-spike comparison between blocking LoadSynchronous() calls and TSoftObjectPtr asynchronous batch streaming.',
      metric: 'Example Build: 142ms hitch → 0.8ms main-thread enqueue',
      tags: ['Streaming', 'SoftRef', 'FStreamable', 'Hitches'],
    },
    {
      id: 'ue-10', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'Thread-Safe UAnimInstance & Motion Warping Fix',
      summary: 'Interactive audit stepping through worker-thread animation crashes and migrating data snapshots into NativeThreadSafeUpdateAnimation.',
      metric: 'Example Build: 0 race warnings under ParallelAnimEval',
      tags: ['Animation', 'Threading', 'MotionWarping', 'C++'],
    },
    {
      id: 'ue-11', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'Nanite Foliage & Lumen GI Atmosphere Lab',
      summary: 'Procedural twilight citadel canvas with dynamic sun elevation, brazier intensity, volumetric fog density, and Nanite cluster telemetry.',
      metric: 'Example Build: 3 dynamic light rigs + fog scattering',
      tags: ['Lumen GI', 'Nanite', 'Atmosphere', 'Lighting'],
    },
    {
      id: 'ue-12', domain: 'ue', domainLabel: 'UE5 / C++',
      title: 'AI C++ Code Evaluation Workbench (4 Cases)',
      summary: 'Interactive evaluation desk with 4 AI-generated UE5 C++ snippets: diagnose bugs, select severity, and reveal structured training rubrics.',
      metric: 'Example Build: 4 rubric cases · diff + rationale',
      tags: ['AI Training', 'Code Review', 'Rubric', 'UE5 C++'],
    },

    // ---- Domain B: Fortnite Creative, UEFN & Verse (12) ----
    {
      id: 'vs-01', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Round Manager & Async Concurrency Fix (race: / sync:)',
      summary: 'Interactive execution timeline comparing leaky uncancelled Spawn tasks against structured race: and sync: Verse concurrency blocks.',
      metric: 'Example Build: 0 orphaned coroutines across 12 rounds',
      tags: ['Verse', 'race:', 'sync:', 'Concurrency'],
    },
    {
      id: 'vs-02', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Persistent Player Loadout & weak_map Schema',
      summary: 'Live simulated Verse persistable class inspector validating versioned weak_map(player, loadout_data) migrations and bounds checks.',
      metric: 'Example Build: v1 → v2 schema migration safe',
      tags: ['weak_map', 'persistable', 'Verse', 'Schema'],
    },
    {
      id: 'vs-03', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Guard Spawner Wave Director & Escalation Curve',
      summary: 'Playable arena wave spawner canvas plotting enemy count, HP scaling, and spawn cadence budgets per round.',
      metric: 'Example Build: 10 escalation waves · cap enforced',
      tags: ['UEFN', 'Wave Director', 'Pacing', 'Canvas'],
    },
    {
      id: 'vs-04', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Custom Verse UI HUD & Elimination Feed (canvas)',
      summary: 'Interactive simulator mirroring canvas_slot anchoring, dynamic kill-feed fade queues, and viewport safe-zone margins.',
      metric: 'Example Build: 5-row FIFO feed + safe-zone guide',
      tags: ['Verse UI', 'canvas_slot', 'HUD', 'Safe Zone'],
    },
    {
      id: 'vs-05', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Failable Expression (option / if []) Safety Audit',
      summary: 'Edge-case tester showing Verse decides/failable semantics across array indexing, map lookups, and uninitialized option unpacking.',
      metric: 'Example Build: 6 edge cases · compile-safe guards',
      tags: ['decides', 'option', 'if []', 'Verse Safety'],
    },
    {
      id: 'vs-06', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'UEFN 100K Island Memory Budget Calculator',
      summary: 'Interactive asset-tier allocator summing meshes, textures, VFX, devices, and audio against UEFN’s 100,000 memory unit ceiling.',
      metric: 'Example Build: Live 100K ceiling + tier warnings',
      tags: ['Memory', '100K Limit', 'UEFN', 'Optimization'],
    },
    {
      id: 'vs-07', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Capture-Point Territory Control Device Logic',
      summary: 'Live top-down multiplayer zone canvas demonstrating contested pauses, team-count capture multipliers, and score tick events.',
      metric: 'Example Build: 3 states · contested freeze verified',
      tags: ['Territory', 'Multiplayer', 'Verse', 'Events'],
    },
    {
      id: 'vs-08', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Boss Arena Phase Sequencer (suspends)',
      summary: 'Runnable state-machine demo stepping a dark-fantasy boss through Idle, Cleave, Ember Storm, and Enrage phases with cancelable telegraph timers.',
      metric: 'Example Build: 4 phases · telegraph + interrupt hooks',
      tags: ['suspends', 'Boss AI', 'State Machine', 'Verse'],
    },
    {
      id: 'vs-09', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Damage Multiplier & Shield Regen Math Verifier',
      summary: 'Interactive curve tester checking headshot multipliers, shield overflow absorption, and clamp guards for negative or NaN values.',
      metric: 'Example Build: Overflow clamped · curve plotted live',
      tags: ['Combat Math', 'Shields', 'Clamping', 'QA'],
    },
    {
      id: 'vs-10', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Teleport Hub & Matchmaking Queue Integrity Audit',
      summary: 'Interactive queue simulator verifying atomic party locks, mid-countdown disconnect recovery, and duplicate-entry rejection.',
      metric: 'Example Build: 0 ghost slots across disconnect tests',
      tags: ['Matchmaking', 'Queues', 'State Integrity', 'UEFN'],
    },
    {
      id: 'vs-11', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Spatial Audio Zone & Reverb Attenuation Map',
      summary: 'Top-down interactive canvas plotting inner/outer falloff radii, reverb wet/dry mix, and cross-fade blending as a player moves.',
      metric: 'Example Build: 4 acoustic zones · real-time listener',
      tags: ['Spatial Audio', 'Attenuation', 'Reverb', 'Canvas'],
    },
    {
      id: 'vs-12', domain: 'vs', domainLabel: 'UEFN / VERSE',
      title: 'Verse UI Shop Modal — Validation & Error-Handling Review',
      summary: 'Interactive purchase simulator auditing double-click race guards, insufficient-currency feedback, and inventory-full rollback.',
      metric: 'Example Build: 5 edge cases · idempotent transactions',
      tags: ['Shop UI', 'Validation', 'UX Copy', 'Verse'],
    },

    // ---- Domain C: Agentic AI & LLM Evaluation (12) ----
    {
      id: 'ai-01', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'Multi-Agent UE5 Code Reviewer',
      summary: 'Step-by-step interactive trace player walking a PR snippet through Planner, Static Check, Critic, and Patcher agent stages.',
      metric: 'Example Build: 4-agent pipeline · structured JSON trace',
      tags: ['Multi-Agent', 'Trace', 'Code Review', 'Pipeline'],
    },
    {
      id: 'ai-02', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'Tool-Calling JSON Schema Self-Healing Validator',
      summary: 'Editable JSON payload checker detecting type mismatches, trailing commas, and missing required fields with one-click auto-repair.',
      metric: 'Example Build: Real browser-side schema validation',
      tags: ['JSON Schema', 'Tool Calls', 'Auto-Repair', 'Eval'],
    },
    {
      id: 'ai-03', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'RLHF Preference Ranking Rubric (A vs B)',
      summary: 'Interactive side-by-side grader comparing two candidate answers explaining Blueprint vs C++ tradeoffs across 4 weighted axes.',
      metric: 'Example Build: 4-axis rubric · justification builder',
      tags: ['RLHF', 'Preference', 'Rubric', 'Annotation'],
    },
    {
      id: 'ai-04', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'Hallucinated UE5 API Detector (v5.0–5.5)',
      summary: 'Interactive API grounding scanner flagging invented UE5 method names, deprecated v4 headers, and mismatched signatures.',
      metric: 'Example Build: 10 curated API checks · version-tagged',
      tags: ['Hallucination', 'UE5 API', 'Grounding', 'QA'],
    },
    {
      id: 'ai-05', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'RAG Citation & Source-Clause Verifier',
      summary: 'Sentence-level claim verifier highlighting supported statements, missing policy exceptions, and invented deadlines against source text.',
      metric: 'Example Build: 3 clause verdicts · inline highlight',
      tags: ['RAG', 'Citations', 'Fact-Check', 'Policy'],
    },
    {
      id: 'ai-06', domain: 'ai', domainLabel: 'AI EVALS',
      title: '40-Case Synthetic Regression Eval Matrix',
      summary: 'Interactive 40-cell matrix mirroring resume sample counts (28 passed, 12 planted bugs caught) with click-to-inspect diffs.',
      metric: '28 passed · 12 planted errors flagged (Synthetic Test Data)',
      tags: ['Regression', '40 Cases', 'Eval Matrix', 'QA'],
    },
    {
      id: 'ai-07', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'Prompt-Injection & Sandbox Guardrail Audit',
      summary: 'Interactive adversarial prompt console testing role overrides, delimiter escapes, and exfiltration probes against a policy filter.',
      metric: 'Example Build: 6 attack classes · rule trace',
      tags: ['Safety', 'Injection', 'Guardrails', 'Red Team'],
    },
    {
      id: 'ai-08', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'Autonomous Compiler-Error Fix Loop',
      summary: 'Animated simulation tracking MSVC/UHT build diagnostics through patch proposal, diff verification, and green recompile.',
      metric: 'Example Build: 3-iteration loop → 0 errors',
      tags: ['Compile Loop', 'MSVC', 'UHT', 'Agentic'],
    },
    {
      id: 'ai-09', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'Agent Memory Consolidation Graph',
      summary: 'Interactive node graph comparing short-term scratchpad, episodic session logs, and long-term vector store retrieval decay.',
      metric: 'Example Build: 3 memory tiers · salience filter',
      tags: ['Memory', 'Graph', 'RAG', 'Architecture'],
    },
    {
      id: 'ai-10', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'Token Budget, Latency & Cost-Per-Task Optimizer',
      summary: 'Interactive calculator balancing prompt tokens, output length, cache hit ratio, and model tier to optimize eval batch budgets.',
      metric: 'Example Build: Live cost / p95 latency estimator',
      tags: ['FinOps', 'Tokens', 'Latency', 'Optimization'],
    },
    {
      id: 'ai-11', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'Bilingual Technical Annotation Desk (EN / HI)',
      summary: 'Side-by-side English and Hindi support/technical query annotator with ambiguity flags, intent labels, and translation fidelity checks.',
      metric: 'Example Build: EN/HI pairs · ambiguity rubric',
      tags: ['Bilingual', 'Hindi', 'English', 'Annotation'],
    },
    {
      id: 'ai-12', domain: 'ai', domainLabel: 'AI EVALS',
      title: 'Deterministic Eval Harness & Confusion Matrix',
      summary: 'Live TP/FP/FN/TN interactive calculator computing Accuracy, Precision, Recall, Specificity, and F1 score with threshold guidance.',
      metric: 'Example Build: Real-time Precision / Recall / F1',
      tags: ['Metrics', 'F1 Score', 'Confusion Matrix', 'Eval'],
    },

    // ---- Domain D: UI/UX Design & Fantasy Interface Proof Vault (15) ----
    {
      id: 'ux-01', domain: 'ux', domainLabel: 'UI / UX',
      title: 'AAA Fantasy Combat HUD',
      summary: 'Live boss-arena overlay on bespoke citadel key art with toggleable layer annotations: vitality arcs, compass, boss bar, and cooldowns.',
      metric: 'Example Build: 5 toggleable HUD anatomy layers',
      tags: ['HUD', 'Boss Arena', 'AAA UI', 'Annotations'],
    },
    {
      id: 'ux-02', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Relic Inventory & Forged Greatsword Pedestal',
      summary: 'Interactive gear inspection panel featuring bespoke forged greatsword art, slot switching, rarity accents, and live stat delta bars.',
      metric: 'Example Build: 4 equippable relics · stat diff bars',
      tags: ['Inventory', 'Weapon Inspect', 'RPG UI', 'Rarity'],
    },
    {
      id: 'ux-03', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Astral Constellation Skill Tree',
      summary: 'Zoomable/pannable interactive star-node canvas with prerequisite unlock graphs, brass connecting conduits, and node inspector.',
      metric: 'Example Build: 7 interactive star nodes · zoom/pan',
      tags: ['Skill Tree', 'Canvas', 'Zoom/Pan', 'UX'],
    },
    {
      id: 'ux-04', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Before/After Diegetic Error Modal Redesign',
      summary: 'Interactive toggle contrasting an unhelpful raw crash dialog against an actionable, diegetic fantasy error state with clear recovery.',
      metric: 'Example Build: 3 UX heuristics improved inline',
      tags: ['Error UX', 'Diegetic', 'Before/After', 'Copy'],
    },
    {
      id: 'ux-05', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Forged Design System & WCAG Contrast Checker',
      summary: 'Live obsidian/brass/ember/cyan palette token board with real luminance contrast math calculating exact ratios and AA/AAA badges.',
      metric: 'Example Build: Real-time WCAG 2.2 ratio engine',
      tags: ['Design System', 'WCAG', 'Contrast', 'Tokens'],
    },
    {
      id: 'ux-06', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Agentic AI Command Deck Interface',
      summary: 'Dark-slate node pipeline UI illustrating progressive disclosure across ingest, static analysis, rubric judge, and approval gates.',
      metric: 'Example Build: 4-stage interactive inspect drawer',
      tags: ['AI Deck', 'Pipeline UI', 'Progressive', 'UX'],
    },
    {
      id: 'ux-07', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Mobile Companion Loadout App',
      summary: 'Interactive phone-frame prototype with toggleable thumb-zone reachability heatmap and bottom-sheet gear switcher.',
      metric: 'Example Build: 320px frame + thumb-zone overlay',
      tags: ['Mobile UI', 'Thumb Zone', 'Companion', 'UX'],
    },
    {
      id: 'ux-08', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Colorblindness & Accessibility Simulator',
      summary: 'Live SVG feColorMatrix filter lab testing game rarity & team indicators under Normal, Deuteranopia, Protanopia, Tritanopia & High Contrast.',
      metric: 'Example Build: 5 live vision filters + shape cues',
      tags: ['A11y', 'CVD Filter', 'SVG Matrix', 'Inclusive'],
    },
    {
      id: 'ux-09', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Controller & Keyboard Focus-Ring Game Menu',
      summary: 'Fully playable Arrow-key / Tab / Enter / Escape game menu with animated brass focus ring and simulated gamepad glyph prompts.',
      metric: 'Example Build: Full keyboard & D-pad navigation',
      tags: ['Controller', 'Focus Ring', 'Keyboard', 'Menu'],
    },
    {
      id: 'ux-10', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Niagara VFX Art-Direction Gallery',
      summary: 'Multi-effect interactive canvas switcher showcasing procedural Solar Slash, Frost Nova, and Arcane Vortex timing & palette sheets.',
      metric: 'Example Build: 3 live shader presets · beat timeline',
      tags: ['VFX Art', 'Timing', 'Shader Canvas', 'Gallery'],
    },
    {
      id: 'ux-11', domain: 'ux', domainLabel: 'UI / UX',
      title: 'UEFN Floating Island Sightline & Flow Map',
      summary: 'Bespoke floating-island vista overlaid with toggleable leading lines, focal anchors, choke zones, and rotation path vectors.',
      metric: 'Example Build: 3 toggleable level-design overlays',
      tags: ['Level Design', 'Sightlines', 'Flow', 'UEFN'],
    },
    {
      id: 'ux-12', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Optical Typography Scale & Tracking Lab',
      summary: 'Interactive Cinzel / Inter / JetBrains Mono specimen testing font-size, weight, letter-spacing, and line-height against dark surfaces.',
      metric: 'Example Build: Live CSS token export preview',
      tags: ['Typography', 'Tracking', 'Cinzel', 'Scale'],
    },
    {
      id: 'ux-13', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Interactive Radial Ability Wheel',
      summary: 'Clickable and hoverable SVG radial wheel with live animated cooldown sweeps, slot tooltips, and quick-cast keyboard triggers (1–6).',
      metric: 'Example Build: 6 abilities · live cooldown timers',
      tags: ['Radial UI', 'SVG', 'Cooldowns', 'HUD'],
    },
    {
      id: 'ux-14', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Payment / Refund Status UX Redesign',
      summary: 'Before/after comparison transforming ambiguous pending-refund phrasing into a clear 4-step status timeline with deadline transparency.',
      metric: 'Resume-aligned motif: clear timeline + deadline copy',
      tags: ['Fintech UX', 'Microcopy', 'Timeline', 'Before/After'],
    },
    {
      id: 'ux-15', domain: 'ux', domainLabel: 'UI / UX',
      title: 'Cinematic Main Menu & Audio/Accessibility Settings',
      summary: 'Tabbed AAA game settings shell covering Display, Audio Mix, Controls, and Accessibility with live slider previews and reset confirmation.',
      metric: 'Example Build: 4 tabbed shells · live preview bar',
      tags: ['Settings UI', 'AAA Menu', 'Audio Mix', 'A11y'],
    },
  ],

  // REAL EXPERIENCE TIMELINE sourced from attached Resume PDF (36 months: Dec 2023 – Nov 2026)
  experiences: [
    {
      id: 'exp-1',
      studio: 'Turing',
      role: 'Software Engineer & Coding AI Trainer — Remote Contract',
      dates: 'Apr – Nov 2026 · 8 mo · Remote',
      summary: 'From Resume PDF — Authored Python and SQL evaluation challenges, reference solutions, and repeatable pytest regression suites across model versions.',
      bullets: [
        'Wrote 120 Python and SQL challenges with reference solutions, adding tests for empty inputs, duplicate rows, and missing values to catch plausible but incorrect answers.',
        'Ran both model versions on identical cases with pytest; isolated 17 regressions involving missing values and added them to the repeatable test suite.',
      ],
      decisionPrompt: 'Two model versions pass all standard test rows, yet Model B silently skips `NULL` values during a SQL aggregation. How should the evaluation suite catch this?',
      decisionAnswer: 'HIGH — Regression Fixture Required. Add dedicated edge-case fixtures containing empty sets, duplicate rows, and `NULL` / missing values, compare both model versions deterministically with `pytest`, and lock the failing case into the permanent regression suite.',
    },
    {
      id: 'exp-2',
      studio: 'iMerit',
      role: 'UI/UX AI Trainer — Part-Time',
      dates: 'Aug 2025 – Mar 2026 · 8 mo · Pune',
      summary: 'From Resume PDF — Evaluated AI-generated mobile interfaces in Figma for legibility, contrast, navigation, and actionable payment error messaging.',
      bullets: [
        'Reviewed 180 AI-generated mobile screens in Figma, scoring readable labels, contrast, navigation clarity, and error-message usefulness.',
        'Authored paired payment-error examples helping reviewers distinguish messages with a clear next step from those that only repeated the error.',
      ],
      decisionPrompt: 'An AI-generated checkout error screen shows: "Payment error occurred. Code 502. Try again." Why does this score poorly in UI/UX evaluation?',
      decisionAnswer: 'FAILS Actionable Error Recovery. It repeats a cryptic code without stating whether the user was charged or giving a clear next step. Prefer plain language ("Payment didn’t complete — no charge was captured"), status verification cue, and distinct primary/secondary actions.',
    },
    {
      id: 'exp-3',
      studio: 'Scale AI',
      role: 'Product Operations Intern — Finance AI Training',
      dates: 'Jun – Jul 2025 · 2 mo · Pune',
      summary: 'From Resume PDF — Reconciled sample payment records with bank settlements in Excel and turned mismatches into labelled AI evaluation cases.',
      bullets: [
        'Compared 300 sample payment records with bank settlements in Excel; flagged 12 mismatches and grouped them by root cause for the finance team.',
        'Converted the 12 mismatches into labelled cases and rejected model responses that described pending refunds as completed payments.',
      ],
      decisionPrompt: 'A model describes a refund as "Completed" because an internal ticket is closed, while settlement status remains `PENDING`. How do you label it?',
      decisionAnswer: 'HIGH SEVERITY — State Hallucination. Pending settlement cannot be reported as completed payout. Reference answer must clearly distinguish initiated/pending status from settled credit and cite the exact record mismatch.',
    },
    {
      id: 'exp-4',
      studio: 'Surge AI',
      role: 'Legal AI Trainer — Part-Time',
      dates: 'Sep 2024 – May 2025 · 9 mo · Remote',
      summary: 'From Resume PDF — Annotated contract clauses for deadlines, cancellation rules, and exceptions, linking every reference answer directly to source text.',
      bullets: [
        'Annotated 95 sample agreements for deadlines, cancellation terms, and exceptions, linking each reference answer to its supporting clause.',
        'Compared model summaries against original clauses; flagged missing exceptions and added examples where a correct answer must state that no deadline is specified.',
      ],
      decisionPrompt: 'A summary invents "refund within 7 business days" when the source clause lists no fixed deadline for flagged disputes. What is the correct rubric verdict?',
      decisionAnswer: 'CRITICAL — Invented Deadline / Unsupported Claim. Flag the hallucinated timeline and require the reference answer to explicitly acknowledge that no fixed deadline is stated in the source text.',
    },
    {
      id: 'exp-5',
      studio: 'Appen',
      role: 'AI Data Annotator — Part-Time',
      dates: 'Dec 2023 – Aug 2024 · 9 mo · Remote',
      summary: 'From Resume PDF — Annotated bilingual English and Hindi support queries, removed duplicate prompts before splitting datasets, and documented ambiguous cases.',
      bullets: [
        'Labelled 600 English and Hindi support queries covering UPI transfers, refunds, and duplicate debits, writing concise explanations for ambiguous cases.',
        'Removed duplicate prompts with Python before dataset splitting and documented 24 ambiguous cases for shared reviewer resolution.',
      ],
      decisionPrompt: 'Why must duplicate prompts be removed with Python *before* creating train/evaluation splits?',
      decisionAnswer: 'Prevents Data Leakage. If identical or near-duplicate queries appear in both training and held-out evaluation splits, benchmark metrics reflect memorization instead of real generalization.',
    },
  ],

  skills: [
    {
      group: 'Software Engineering (Resume)',
      desc: 'Verified languages, APIs, testing stacks, and data reconciliation tools from attached resume.',
      tags: ['Python', 'SQL', 'JavaScript', 'TypeScript', 'FastAPI', 'REST APIs', 'JSON Schema', 'SQLite', 'PostgreSQL', 'pandas', 'Excel', 'pytest', 'Jest', 'Git', 'Docker', 'GitHub Actions'],
    },
    {
      group: 'AI Training & Evaluation (Resume)',
      desc: 'Core evaluation competencies practiced across 36 months (Dec 2023 – Nov 2026).',
      tags: ['Training Data', 'EN / HI Annotation', 'Deduplication', 'RLHF Ranking', 'Scoring Rubrics', 'Held-out Evals', 'Precision / Recall', 'Confusion Matrix', 'Source Verification'],
    },
    {
      group: 'Interfaces & UX Review (Resume)',
      desc: 'UI usability, error-state microcopy, accessibility, and mobile navigation evaluation.',
      tags: ['React', 'HTML', 'CSS', 'Figma', 'Error Messages', 'WCAG Contrast', 'CVD Simulation', 'Mobile Navigation', 'Before/After UX'],
    },
    {
      group: 'UE5 / C++ Showcase (Example Builds)',
      desc: 'Original interactive showcase prototypes built inside this portfolio vault (demos/ue-01..12).',
      tags: ['GAS', 'FScopedPredictionWindow', 'TObjectPtr', 'TWeakObjectPtr', 'FTimerHandle', 'Enhanced Input', 'EQS / BT', 'OnRep_', 'FStreamableManager', 'Niagara Concepts'],
    },
    {
      group: 'UEFN / Verse Showcase (Example Builds)',
      desc: 'Original interactive showcase blueprints built inside this portfolio vault (demos/vs-01..12).',
      tags: ['Verse', 'race: / sync:', 'suspends', 'decides / option', 'weak_map', 'canvas_slot', '100K Memory Cap', 'Boss Sequencers', 'Audio Zones'],
    },
    {
      group: 'Languages (Resume)',
      desc: 'Multilingual annotation, review, and clear technical writing.',
      tags: ['English', 'Hindi', 'Marathi', 'Technical Writing', 'Unified Diffs'],
    },
  ],

  credentials: {
    education: [
      { title: 'PG Diploma in UI UX Design', org: 'AND Academy — Online programme (user research, prototyping & UI design)', date: 'Aug 2025 – Oct 2026' },
      { title: 'B.B.A. LL.B. (Honours), 5-year integrated degree', org: 'Symbiosis Law School, Pune — CGPA 8.4/10', date: 'Sep 2020 – Jun 2025' },
      { title: 'Diploma in Programming', org: 'Indian Institute of Technology Madras — Databases & web app dev', date: 'Sep 2023 – Aug 2024' },
      { title: 'Class XII, CBSE Commerce with Mathematics', org: 'Delhi Public School Pune — Board result 89%', date: 'Apr 2018 – Jul 2020' },
      { title: 'Class X, CBSE', org: 'Delhi Public School Pune — Board result 92%', date: 'Apr 2017 – Mar 2018' },
    ],
    certifications: [
      { title: 'Google Cloud Associate Cloud Engineer', org: 'Professional Certification (Resume PDF)', date: 'Sep 2026' },
      { title: 'Google Cloud Generative AI Leader', org: 'Professional Certification (Resume PDF)', date: 'Mar 2026' },
      { title: 'AWS Certified AI Practitioner', org: 'Professional Certification (Resume PDF)', date: 'Nov 2025' },
      { title: 'GitHub Foundations', org: 'Professional Certification (Resume PDF)', date: 'Feb 2025' },
      { title: 'Generative AI with Large Language Models', org: 'DeepLearning.AI & AWS', date: 'Jul 2026' },
      { title: 'Generative AI for UI UX Design Specialization', org: 'IBM', date: 'May 2026' },
      { title: 'Google UX Design Professional Certificate', org: 'Google', date: 'Aug 2025 – Jan 2026' },
      { title: 'AI Applications in Marketing & Finance / AI & Law / Google AI Essentials', org: 'UPenn · Lund University · Google', date: '2024 – 2025' },
    ],
    awards: [
      { title: 'Refund assistant evaluation (Resume Project)', org: '40 synthetic replies · 12 planted errors flagged · 28 passed', date: 'Aug – Oct 2026' },
      { title: 'Refund status and consumer rights (Resume Project)', org: 'Figma redesign after reviewing 3 apps · 5 student testers succeeded', date: 'Jan – Apr 2026' },
      { title: 'UPI expense tracker (Resume Project)', org: 'Python & SQLite · 8 duplicate/reversal checks vs Excel', date: 'Oct – Dec 2024' },
      { title: 'Coursework: NLSIU Contracts · Google Figma · UMich Python DB · Macquarie Excel', org: 'From attached Resume PDF', date: '2023 – 2025' },
    ],
  },

  workbenchCases: [
    {
      id: 'wb-1',
      label: 'Case 1: GC Raw Ptr',
      severity: 'CRITICAL',
      prompt: 'Store a reference to the nearest enemy inside an Ability Component so a delayed slash can read its location after 0.6s.',
      code: `UCLASS()
class UBladeComponent : public UActorComponent {
  GENERATED_BODY()
public:
  AActor* LockedTarget; // AI-generated line
  void ExecuteDelayedSlash() {
    if (LockedTarget) {
      FVector Pos = LockedTarget->GetActorLocation();
      SpawnSlashFX(Pos);
    }
  }
};`,
      options: [
        { id: 'a', text: 'Safe as written because `if (LockedTarget)` prevents null crashes.', ok: false },
        { id: 'b', text: 'Dangling pointer crash risk: non-UPROPERTY raw pointer is invisible to GC/pending-kill; use TWeakObjectPtr and check Get().', ok: true },
        { id: 'c', text: 'Only fails on Dedicated Servers; fine in single-player PIE.', ok: false },
      ],
      rubric: 'Severity: CRITICAL. `if (LockedTarget)` is true for non-null dangling pointers whose UObject was destroyed during the 0.6s delay. Correct fix: `TWeakObjectPtr<AActor> LockedTarget;` plus `if (AActor* Target = LockedTarget.Get())`. Note why `TWeakObjectPtr` beats `TObjectPtr` here: the component does not own the enemy actor’s lifetime.',
    },
    {
      id: 'wb-2',
      label: 'Case 2: Anim Thread',
      severity: 'HIGH',
      prompt: 'Read pawn velocity and GroundSpeed on the Animation thread for BlendSpace evaluation.',
      code: `void UHeroAnimInstance::NativeThreadSafeUpdateAnimation(float DeltaSeconds) {
  Super::NativeThreadSafeUpdateAnimation(DeltaSeconds);
  APawn* Pawn = TryGetPawnOwner();
  if (Pawn && Pawn->GetWorld()) {
    Speed = Pawn->GetVelocity().Size2D(); // AI-generated line
  }
}`,
      options: [
        { id: 'a', text: 'Unsafe GameThread UObject access inside worker thread; cache Velocity in NativeUpdateAnimation or Property Access.', ok: true },
        { id: 'b', text: 'Totally safe because GetVelocity() is marked const.', ok: false },
        { id: 'c', text: 'Needs `Tick()` enabled on the Animation Blueprint instead.', ok: false },
      ],
      rubric: 'Severity: HIGH. `NativeThreadSafeUpdateAnimation` runs on a worker thread where calling `TryGetPawnOwner()->GetWorld()` or dereferencing arbitrary UObject methods triggers thread-safety checks / race conditions. Snapshot raw values (e.g., `FVector CachedVelocity`) in `NativeUpdateAnimation` on the game thread or use UE5 Thread-Safe Property Access.',
    },
    {
      id: 'wb-3',
      label: 'Case 3: Sync Hitch',
      severity: 'MEDIUM',
      prompt: 'Load a high-resolution Niagara slash effect when the player unlocks a legendary relic mid-combat.',
      code: `void URelicManager::OnRelicEquipped(TSoftObjectPtr<UNiagaraSystem> FXAsset) {
  UNiagaraSystem* Loaded = FXAsset.LoadSynchronous(); // AI-generated line
  ActiveSlashFX = Loaded;
}`,
      options: [
        { id: 'a', text: 'Best practice because `LoadSynchronous()` guarantees non-null.', ok: false },
        { id: 'b', text: 'Causes main-thread frame hitch mid-combat; queue async load via FStreamableManager::RequestAsyncLoad with safe fallback.', ok: true },
        { id: 'c', text: 'Only impacts editor compile time, never packaged builds.', ok: false },
      ],
      rubric: 'Severity: MEDIUM/HIGH (Hitch). `LoadSynchronous()` blocks the GameThread until disk I/O and decompression finish (commonly 40–180ms spikes). Use `UAssetManager::GetStreamableManager().RequestAsyncLoad(FXAsset.ToSoftObjectPath(), FStreamableDelegate::CreateWeakLambda(this, ...))` and keep a lightweight cached fallback VFX ready until loaded.',
    },
    {
      id: 'wb-4',
      label: 'Case 4: Verse Race',
      severity: 'HIGH',
      prompt: 'End a UEFN duel round when either the 60s clock expires OR one team hits 0 players alive.',
      code: `StartRound()<suspends> : void =
  spawn{ RunCountdown(60.0) }     # AI-generated line
  spawn{ WaitForElimination() }   # Uncancelled sibling!
  EndRound()`,
      options: [
        { id: 'a', text: 'Spawning both tasks lets `EndRound()` wait correctly until one finishes.', ok: false },
        { id: 'b', text: 'Both tasks detach immediately so `EndRound()` executes on frame 0 and leaks coroutines; wrap them in `race:`.', ok: true },
        { id: 'c', text: 'Verse automatically kills spawned coroutines when the function returns.', ok: false },
      ],
      rubric: 'Severity: HIGH (Logic + Leak). In Verse, `spawn{}` starts an independent async task and returns immediately without awaiting completion, so `EndRound()` fires instantaneously while both tasks keep running in the background. Use structured concurrency: `race: { RunCountdown(60.0); WaitForElimination() }` before `EndRound()`.',
    },
  ],

  matrixCases: Array.from({ length: 40 }, (_, i) => {
    const id = i + 1;
    const plantedBugIndices = [3, 7, 11, 14, 18, 21, 24, 27, 30, 33, 36, 39];
    const isFlag = plantedBugIndices.includes(id);
    const categories = ['Policy Grounding', 'UE5 C++ API', 'Verse Syntax', 'Refund Timeline', 'Duplicate Row', 'Edge-Case Null'];
    const cat = categories[i % categories.length];
    return {
      id,
      code: `TC-${String(id).padStart(2, '0')}`,
      status: isFlag ? 'flagged' : 'passed',
      category: cat,
      detail: isFlag
        ? `Planted error flagged (${cat}): Output asserted an unsupported claim or omitted a mandatory guard/exception. Caught by synthetic evaluation check.`
        : `Unchanged synthetic fixture (${cat}): Output matched source clause, schema, and rubric with zero false positives.`,
    };
  }),
};
