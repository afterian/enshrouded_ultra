# Phase 1 results · 31 December 2026

[Validation run](https://github.com/afterian/enshrouded_ultra/actions/runs/53034398848) · [source snapshot](https://github.com/afterian/enshrouded_ultra/tree/594b1786a87a371ab64fa3cf615dcd4fce64f276) · [Kiln tag](https://github.com/Kiln-Team/kiln/tree/v0.2.0-dev.33.47)

| Check | Findings |
| --- | --- |
| Windows and Linux runtime | Official 0.2.0-dev.33.47 verified, 838 files installed in each temporary client fixture. Removal checks passed. Each fixture used an empty exe marker. No game binaries ran. |
| Distribution | Initial host returned HTTP 403 from CI. Official Kiln-Team release fallback worked with the same pinned SHA-256 values. Never retry a checksum mismatch as a mirror failure. |
| Blender 4.0.2 | Two GLBs with 3,780 and 364 triangles, five primitives each. Position, normal, tangent, UV, vertical limits and five materials passed. Both icon PNGs have 256 × 256 RGBA headers. Draco is optional and unused. |
| Content | Amber Press and Amber Seal passed the tagged JSON schema. Cross-references matched the cook GUID and workshop. The inherited collision fit and visual quality still need inspection in a client. |
| SDK and persistence | On Windows and Ubuntu, .NET 10 produced previews 60 and 61 with zero warnings and errors. The C# module preserved a token through a JSON round trip and passed independent-world and disabled-config checks. These checks run outside the game. |
| Installation and updates | All 11 Python tests passed on each platform. Both verified an install, update, unchanged retry, data marker and backup. Linux repeated the sequence using the exact Windows packages. Windows preview 61 SHA-256 was `20eaa3ba1d1f1791a46e4da59d24cee72d986d702cd48b7b74d905321422cfae`. Independent Linux compilation produced different bytes. Distribute one build to all clients. |

## What remains unproven

- Local Windows execution could not start a shell. The local Steam build number, executable digest and any uncommitted source changes are unknown. No Steam configuration, live game install or save was used. The public installation preview is separate.
- The in-game model cook needs a completed client copy. This CI run did not produce the portable generated material and asset index files. Neither an SDK package nor a valid glTF proves that the game can draw the press. The direct Steam wrapper also needs a local cook on first use and on relevant updates.
- No disposable world was launched. Station placement, actual 12-second recipe, exact sidecar match, state after restart or update, multiplayer authority, input contention, physical Deck and Proton behavior remain open. Follow [the lab procedure](phase1.md). Record the world token, initial and final inventories, host and client builds, package digest and relevant log excerpts before closing these checks.
- Treat NPC scheduling, genetic identity across stack operations and runtime mesh generation as experiments. See [the port plan](roadmap.md).
