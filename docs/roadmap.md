# A working settlement, one production chain at a time

One Kiln mod ID, one package, matching clients and host. Keep app-specific code in adapters. The first end-to-end chain is resin and twigs → amber seal → charged seal → conduit order → villager delivery. An ordinary player must be able to finish each job before automation can perform it.

## Source review

Reviewed the GitHub sources for the three named Stardew projects. Windows checkout access failed, so local changes and any unpublished systems are outside this review. No Stardew code, game art or third-party game data has been copied into the mod. Before importing a core, record the owner, exact commit, license or explicit distribution rights, dependency list and retained notices. Keep fixtures with the imported algorithms.

| Source | Keep and test | Replace |
| --- | --- | --- |
| [Thaumaturge core](https://github.com/afterian/stardewthaumaturge/tree/main/src/StardewThaumaturge.Core) | Wellsprings.cs depletion and weighted region selection, Rules.cs jar quantities, stability and mishap chance, Almanac.cs purchase prerequisites, Catalog.cs ritual requirements | The X/Y day and location model needs 3D anchors and a host clock. Replace Stardew item IDs, sprite frames, named locations and progression values. |
| [WellspringService](https://github.com/afterian/stardewthaumaturge/blob/main/src/StardewThaumaturge/Wellsprings/WellspringService.cs) | Host ownership of spawning and depletion | Replace SMAPI events, map tiles, farm modData and peer messages. Accept a target from the player, derive all energy amounts on the host. |
| [Energistics core](https://github.com/afterian/stardewenergistics/tree/main/src/StardewEnergistics.Core) | Graph/NetworkGraphBuilder.cs union-find and single-core rule, Storage/StorageIndex.cs disk fill and reverse extraction order, Power/PowerLedger.cs battery-first all-or-nothing draw, Crafting/CraftPlanner.cs stock use, surplus, cycle and missing-input handling | Replace wire tiles with explicit 3D sockets. Replace quality and flavor keys, host tick costs and fuel types. Never pool individualized gear or genetics by item name. |
| [PowerService](https://github.com/afterian/stardewenergistics/blob/main/src/StardewEnergistics/Power/PowerService.cs) | Link power to machines and keep manual withdrawal available on power loss | Replace per-day events, tile invalidation and object modData with host network revisions, typed inventory operations and verified instance storage. |
| [Mod Master deployment](https://github.com/afterian/stardewmodmaster/tree/main/deploy) | One installation, launch-time updates, last good copy and a moving test feed | Keep Ultra's existing Actions pipeline and single package. No Stardew watcher, Steam library edit or SMAPI dependency in the mod. |

## Implementation order and acceptance criteria

1. **Amber Press.** Follow [the lab checklist](phase1.md). Gate all new content on a real cook, in-base placement, clean restart, update and two-player withdrawal. Record client and host builds and package digest.
2. **Forestry.** Add one apiary, two original bee strains, pollination and resin yield. Start with stable species IDs and authored meshes. Test instance tags through split, merge, death, drop, chest, trade, reconnect and restart with two peers. If state is lost, keep breeding pairs in a host apiary record and issue only stock strains. For bonsai, persist a seed and pruning choices, use pre-cooked variants until runtime geometry, replication, collision and Deck frame times are demonstrated.
3. **Thaumaturge.** Bring across the tested rule subset first. One wellspring charges a wand, a scan pays research once, an almanac entry opens alchemy, and jars store essence. Add magical trees and an infusion altar with staged rings, pedestal beams and a final burst timed to the host's ritual phase. Reserve inputs before the effect, settle exactly once and recover interrupted rituals without duplicating rewards. Golems start with one bounded haul route.
4. **Energistics.** Connect a carved crystal core, two disks, a rune terminal and a conduit. Test a graph split, a second core, a disconnected machine and depleted power. Add host-validated previews, reserved inputs, output capacity checks and idempotent crafting orders. Only link charged seals to power after quantities survive a crash and replay.
5. **Villagers.** Locate and review the Lot Zero source and rights before porting routines. Probe a server-owned resident walking to the press, using it and returning an item across unload and reconnect. If pathing or custom schedules fail, expose work orders at a settlement board. No dependency on a separate life-sim executable.
6. **Integration.** Let one resident fulfill a terminal request using apiary resin, the press and an enchanted seal. Rejoin twice, restart during production, interrupt a conduit and retry the order. Assert one delivered item, conserved inputs, no negative energy and a single owner for every reserved stack.

## Multiplayer boundaries

Kiln's native workshop owns the proof inventory. Later commands should carry a request ID, target, operation and expected revision. Resolve the sender on the server, validate base rights, distance, quantities and revision, then commit once and replicate the outcome. Refuse stale or mismatched clients before a transaction. Persist receipts with the same save as their state and test recovery before enabling automatic payouts. Never trust client-provided prices, XP, yields, balances or random rolls.
