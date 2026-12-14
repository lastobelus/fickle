using UnrealBuildTool;

public class FicklePreview : ModuleRules
{
    public FicklePreview(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
        PrivateDependencyModuleNames.AddRange(new[] {
            "ApplicationCore", "HTTP", "Json", "Slate", "SlateCore"
        });
        PublicFrameworks.Add("AppKit");
    }
}
