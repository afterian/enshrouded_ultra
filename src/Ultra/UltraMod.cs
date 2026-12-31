using Kiln;

namespace EnshroudedUltra;

public sealed class UltraMod : Mod
{
    private readonly IModule[] modules = [new Forestry()];

    public override void OnLoad()
    {
        Log.Info("Ultra loaded. Amber Press and Amber Seal definitions use Kiln Blocks.");
    }

    // A both-side mod can remain loaded across world changes. Resolve the current
    // world's handles in the host callback. Never cache a previous world's data.
    [Subscribe]
    private void Joined(PlayerJoinedEvent e)
    {
        if (!Lifecycle.IsServerRunning || !Saves.Available)
            return;

        if (WorldData.Loaded == DataMatch.Older)
        {
            Log.Warn("Ultra proof suspended. World is newer than the saved mod data.");
            return;
        }

        var state = WorldData.Get<Settlement>("settlement");
        if (state.Schema != Settlement.CurrentSchema)
        {
            Log.Error($"Ultra cannot update settlement schema {state.Schema}. Restore the matching mod and backup.");
            return;
        }

        var settings = WorldConfig<Settings>().Value;
        foreach (var module in modules)
            module.Joined(state, settings);
        if (settings.LogProof)
            Log.Info($"Ultra proof data={WorldData.Loaded} schema={state.Schema} joins={state.Forestry.Joins} token={state.Forestry.Token}");
    }
}
