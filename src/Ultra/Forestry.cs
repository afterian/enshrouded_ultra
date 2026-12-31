namespace EnshroudedUltra;

public sealed class ForestryState
{
    public long Joins { get; set; }
    public string Token { get; set; } = "";
}

internal sealed class Forestry : IModule
{
    // Diagnostic only. The native workshop owns placement, production and
    // inventory, including in-flight crafts. No second payout or client RPC.
    public void Joined(Settlement settlement, Settings settings)
    {
        var proof = settlement.Forestry;
        if (!settings.LogProof) return;
        if (proof.Token.Length == 0) proof.Token = Guid.NewGuid().ToString("N");
        proof.Joins++;
    }
}
