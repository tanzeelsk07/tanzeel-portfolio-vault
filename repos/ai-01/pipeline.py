# EXAMPLE multi-agent review pipeline trace generator
STAGES = [
    ("Planner", "Decompose PR into GC, threading, replication, and frame-budget checks"),
    ("StaticCheck", "Flag raw UObject* pointers and synchronous LoadSynchronous calls"),
    ("Critic", "Verify suggested fix compiles cleanly against UE 5.4+ API"),
    ("Patcher", "Emit minimal unified diff + structured rationale"),
]

def run_trace(snippet: str) -> list:
    return [{"stage": name, "status": "ok", "note": note} for name, note in STAGES]

if __name__ == "__main__":
    print(run_trace("AActor* CachedTarget;"))
