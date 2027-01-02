#include "CombatArchitectureModule.h"

DEFINE_LOG_CATEGORY(LogCombatArch);

void FCombatArchitectureModule::StartupModule()
{
    UE_LOG(LogCombatArch, Log, TEXT("CombatArchitecture runtime module initialized."));
}

void FCombatArchitectureModule::ShutdownModule()
{
    UE_LOG(LogCombatArch, Log, TEXT("CombatArchitecture runtime module shut down."));
}

IMPLEMENT_MODULE(FCombatArchitectureModule, CombatArchitecture)
