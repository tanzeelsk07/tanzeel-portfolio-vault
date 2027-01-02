"""Canonical static review rubric rules for Unreal Engine 5 C++ and UEFN Verse."""

from __future__ import annotations

from ue5_qa.schemas import RubricLanguage, RubricRule

RUBRIC_RULES: tuple[RubricRule, ...] = (
    RubricRule(
        rule_id="UE_GC_RAW_PTR",
        language="cpp",
        severity="CRITICAL",
        title="Raw UObject/AActor member pointer without GC tracking",
        penalty=30.0,
        description="Class member pointers to UObject-derived types without UPROPERTY(), TObjectPtr<>, or TWeakObjectPtr<> risk dangling references after GC.",
        remediation="Wrap owned fields in UPROPERTY() TObjectPtr<T> and non-owning references in TWeakObjectPtr<T>.",
    ),
    RubricRule(
        rule_id="UE_TICK_UNTHROTTLED",
        language="cpp",
        severity="MEDIUM",
        title="Per-frame tick enabled without explicit TickInterval",
        penalty=16.0,
        description="Setting bCanEverTick = true without a non-zero TickInterval or event-driven timer adds steady GameThread overhead.",
        remediation="Disable tick (bCanEverTick = false) and use FTimerHandle/delegates, or configure TickInterval / SetComponentTickInterval.",
    ),
    RubricRule(
        rule_id="UE_ANIM_THREAD_UNSAFE",
        language="cpp",
        severity="HIGH",
        title="Unsafe UObject or World access in NativeThreadSafeUpdateAnimation",
        penalty=28.0,
        description="Worker-thread animation updates must only read cached plain-old-data fields, never call TryGetPawnOwner(), GetWorld(), or Cast<>.",
        remediation="Move UObject/actor queries into NativeUpdateAnimation on the GameThread and cache POD values.",
    ),
    RubricRule(
        rule_id="UE_SERVER_RPC_UNVALIDATED",
        language="cpp",
        severity="CRITICAL",
        title="Server RPC missing WithValidation, _Validate, or HasAuthority()",
        penalty=32.0,
        description="Server RPCs without validation specifiers or authority checks expose multiplayer state to malformed or spoofed packets.",
        remediation="Add WithValidation to UFUNCTION(Server, ...), implement bounds-checked _Validate, and guard _Implementation with HasAuthority().",
    ),
    RubricRule(
        rule_id="UE_SYNC_LOAD_STALL",
        language="cpp",
        severity="MEDIUM",
        title="Blocking LoadSynchronous() or StaticLoadObject() on runtime path",
        penalty=18.0,
        description="Synchronous asset loading on the GameThread causes frame-time hitches during combat or traversal.",
        remediation="Replace with FStreamableManager::RequestAsyncLoad using TSoftObjectPtr and a weak callback lambda.",
    ),
    RubricRule(
        rule_id="VERSE_UNBOUNDED_LOOP",
        language="verse",
        severity="HIGH",
        title="loop: block without Sleep(...) yield or break/return exit",
        penalty=28.0,
        description="An unyielding loop: in Verse hangs or trips the runtime infinite-loop watchdog.",
        remediation="Add Sleep(...) inside loop:, include an explicit break/return exit, or coordinate siblings via race:/sync:.",
    ),
    RubricRule(
        rule_id="VERSE_OPTION_UNSAFE_UNWRAP",
        language="verse",
        severity="HIGH",
        title="Fallible option or map/array access outside failure context",
        penalty=24.0,
        description="Indexing arrays/maps or unwrapping option values with `?` outside if/for/<decides> contexts fails compilation or masks edge cases.",
        remediation="Guard access inside `if (Val := Items[Idx]):` or provide an explicit fallback value.",
    ),
    RubricRule(
        rule_id="VERSE_SHOP_NONATOMIC",
        language="verse",
        severity="CRITICAL",
        title="Currency mutation before balance, bag, or in-flight validation",
        penalty=32.0,
        description="Deducting currency prior to checking Gold >= Cost, BagCount < BagCap, or InFlight? enables double-spend or negative balances.",
        remediation="Validate InFlight?, Cost > 0, BagCount < BagCap, and Gold >= Cost before deducting player currency.",
    ),
)

RULE_MAP: dict[str, RubricRule] = {rule.rule_id: rule for rule in RUBRIC_RULES}


def get_rules_by_language(language: RubricLanguage | None = None) -> list[RubricRule]:
    if language is None:
        return list(RUBRIC_RULES)
    return [rule for rule in RUBRIC_RULES if rule.language == language]
