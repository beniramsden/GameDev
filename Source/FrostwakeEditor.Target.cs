using UnrealBuildTool;
public class FrostwakeEditorTarget : TargetRules
{
    public FrostwakeEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_5;
        ExtraModuleNames.Add("Frostwake");
    }
}
