# Enshrouded Ultra

**Development branch** — The [Amber Press lab](docs/phase1.md), [results](docs/results.md) and [gameplay roadmap](docs/roadmap.md) cover the station candidate. The downloads below are for the separate installation preview. Keep them away from station test saves.

One public Kiln mod for Windows and Steam Deck. This first preview tests installation and updates. It makes no gameplay changes.

## Install or update

Release downloads become available after the first preview is published.

| Platform | Download | Run |
| --- | --- | --- |
| Windows PC | [Install-Enshrouded-Ultra.exe](https://github.com/afterian/enshrouded_ultra/releases/download/test-latest/Install-Enshrouded-Ultra.exe) | Double-click the downloaded installer. |
| Steam Deck | [Install-Enshrouded-Ultra.desktop](https://github.com/afterian/enshrouded_ultra/releases/download/test-latest/Install-Enshrouded-Ultra.desktop) | In Desktop Mode, open Downloads and run the file. If needed, mark it executable under Properties > Permissions. |

1. Install Enshrouded in Steam, launch it once on the account you play with, then close the game and any other Steam games. Back up your worlds before using mods.
2. Run the installer above as your normal user. It finds the game through Steam's library list, including SD cards. It uses an existing Kiln installation or downloads the [official runtime and kilnctl](https://frostdev.io/kiln/download) and verifies their pinned SHA-256 digests. Allow about 180 MB of downloads for a fresh install. Deck requires the standard SteamOS Python 3 and native Steam.
3. Steam closes and restarts if running. Setup edits only Enshrouded in the most recently modified Steam account config and saves a localconfig.vdf.ultra.bak backup. It prints the launch line for manual setup when it finds custom launch options or cannot edit Steam. On shared machines check Properties > Launch Options in the intended account.
4. Press **Play** in Steam. Check the Kiln menu (Insert) for **Enshrouded Ultra** and its version. Use Kiln's default drop-in mod loading. A launcher profile that disables drop-ins can hide this package.

The launcher checks the public test-latest release at every start. It verifies the size, SHA-256, mod ID and version before replacing kiln/mods/enshrouded-ultra.kiln. A network or update error leaves the installed build in place. A new or repaired Kiln runtime and changes to the launcher itself require rerunning setup. No player tokens, admin rights or developer tools are required. Only install releases you trust. Checksums detect damaged downloads and mixed releases, not a compromised publisher.

## Troubleshooting and removal

- Windows stores update.log and the launcher under `%LOCALAPPDATA%\EnshroudedUltra`. Deck uses `~/.local/share/enshrouded-ultra`. Put an empty file named `pause-updates` there to hold the installed build.
- To revert, pause updates, close the game and replace the package with its sibling `.kiln.bak` copy. Remove the pause file to resume updates.
- If another loader owns dinput8.dll, resolve it with Kiln first. For a game patch that breaks Kiln, update Kiln using its official tools.
- To uninstall, remove Ultra's launch line in Steam first. Restore any earlier custom options. Remove only enshrouded-ultra.kiln and its .bak from kiln/mods. If setup installed Kiln and no other mods need it, run the saved kilnctl program with `bundle uninstall --dir "<Enshrouded folder>" --real` before removing the launcher directory. Keep saves and other mods.

## Development

Use Python 3.12. All gameplay features belong under one mod ID. Add declarative rules in mod/content. When a feature needs code, build a Kiln SDK assembly, declare its entry in the same manifest and include its output in the package. Review client requirements before shipping multiplayer changes. Only put public, redistributable files in mod/.

- Run `python -m unittest discover -s tests -v` for the offline fixture tests.
- Run `python deploy/build.py 1` for dist/enshrouded-ultra.kiln and dist/latest.json. The build number becomes the preview suffix.
- GitHub Actions tests Windows and Linux, checks the Deck entry and builds the Windows executable. Use **Actions > Ultra preview > Run workflow** on main for an explicit release, or include `[publish preview]` in the main push's final commit message. Set repository variable `AUTO_PUBLISH` to `true` to roll test-latest forward automatically on successful main pushes. The release uses the built-in Actions token.
- Before inviting players, test both installers against real Steam clients. Confirm a first launch, a second build, an offline launch and uninstall. Check that the original Steam command and controller input survive on Deck.
