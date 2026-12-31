using EnshroudedUltra;
using System.Text.Json;

var module = new Forestry();
var first = new Settlement();
module.Joined(first, new Settings());
var save = JsonSerializer.Serialize(first);
var loaded = JsonSerializer.Deserialize<Settlement>(save)!;
module.Joined(loaded, new Settings());
if (first.Forestry.Token.Length != 32 || first.Forestry.Token != loaded.Forestry.Token ||
    loaded.Forestry.Joins != 2 || loaded.Schema != Settlement.CurrentSchema)
    throw new Exception("Reload lost a marker or changed schema");
var second = new Settlement();
module.Joined(second, new Settings { LogProof = false });
if (second.Forestry.Joins != 0 || second.Forestry.Token != "")
    throw new Exception("Disabled proof changed a world");
module.Joined(second, new Settings());
if (second.Forestry.Token == loaded.Forestry.Token || second.Forestry.Joins != 1)
    throw new Exception("World data leaked");
Console.WriteLine("PASS module JSON round trip, world isolation and config");
