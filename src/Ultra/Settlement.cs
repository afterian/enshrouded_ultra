namespace EnshroudedUltra;

public sealed class Settings
{
    public bool LogProof { get; set; } = true;
}

public sealed class Settlement
{
    public const int CurrentSchema = 1;
    public int Schema { get; set; } = CurrentSchema;
    public ForestryState Forestry { get; set; } = new();
}

internal interface IModule
{
    void Joined(Settlement settlement, Settings settings);
}
