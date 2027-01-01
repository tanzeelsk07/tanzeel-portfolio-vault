using UnrealBuildTool;

public class AnimThreadSafe : ModuleRules
{
    public AnimThreadSafe(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "AnimGraphRuntime", "MotionWarping" });
    }
}
