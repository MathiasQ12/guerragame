using UnrealBuildTool;
public class GuerragameEditorTarget : TargetRules
{
	public GuerragameEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor; DefaultBuildSettings = BuildSettingsVersion.V5; IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_6;
		ExtraModuleNames.Add("Guerragame");
	}
}
