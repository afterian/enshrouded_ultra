# Enshrouded Ultra

One public Kiln mod for Windows and Steam Deck. This first preview tests installation and updates. It makes no gameplay changes.

## Install or update

If the first Windows installer reported HTTP 403, download the EXE again below. A failed first download needs no cleanup.

| Platform | Download | Run |
| --- | --- | --- |
| Windows PC | [Install-Enshrouded-Ultra.exe](https://github.com/afterian/enshrouded_ultra/releases/download/test-latest/Install-Enshrouded-Ultra.exe) | Double-click the downloaded installer. |
| Steam Deck | [Install-Enshrouded-Ultra.desktop](https://github.com/afterian/enshrouded_ultra/releases/download/test-latest/Install-Enshrouded-Ultra.desktop) | In Desktop Mode, open Downloads and run the file. If needed, mark it executable under Properties > Permissions. |

1. Install Enshrouded in Steam, launch it once on the account you play with, then close the game and any other Steam games. Back up your worlds before using mods.
2. Run the installer above as your normal user. It finds the game through Steam's library list, including SD cards. It uses an existing Kiln installation or downloads the [official runtime and kilnctl](https://github.com/Kiln-Team/kiln/releases/tag/v0.2.0-dev.33.47) from GitHub with frostdev.io as a fallback and verifies their pinned SHA-256 digests. Allow about 180 MB of downloads for a fresh install. Deck requires the standard SteamOS Python 3 and native Steam.
3. Steam closes and restarts if running. Setup edits only Enshrouded in the most recently modified Steam account config and saves a localconfig.vdf.ultra.bak backup. It prints the launch line for manual setup when it finds custom launch options or cannot edit Steam. On shared machines check Properties > Launch Options in the intended account.
4. Press **Play** in Steam. Check the Kiln menu (Insert) for **Enshrouded Ultra** and its version. For model-bearing previews, the installer imports Ultra and activates its own Kiln profile before cooking. It refuses to replace unrelated active profiles or hide other legacy Kiln mods.

The launcher checks the public test-latest release at every start. It verifies the size, SHA-256, mod ID and version before replacing kiln/mods/enshrouded-ultra.kiln. A network or update error leaves the installed build in place. Rerun setup once to receive launcher changes. Packs containing original GLB models are imported into a separate Ultra-managed Kiln library, activated, and cooked locally before Play; the first run may take longer. The cooker needs Python (3.10+ on Steam Deck). If cooking fails, the launcher stops before starting the game and logs the reason. No player tokens, admin rights or developer tools are required. Only install releases you trust. Checksums detect damaged downloads and mixed releases, not a compromised publisher.

## Troubleshooting and removal

- Windows stores update.log and the launcher under `%LOCALAPPDATA%\EnshroudedUltra`. Deck uses `~/.local/share/enshrouded-ultra`. Put an empty file named `pause-updates` there to hold the installed build.
- To revert, pause updates, close the game and replace the package with its sibling `.kiln.bak` copy. Remove the pause file to resume updates.
- If another loader owns dinput8.dll, resolve it with Kiln first. For a game patch that breaks Kiln, update Kiln using its official tools.
- To uninstall, remove Ultra's launch line in Steam first. Restore any earlier custom options. If the active profile is Enshrouded Ultra, deactivate it using the saved kilnctl program with `client activate --deactivate --dir "<Enshrouded folder>" --real`. Remove only enshrouded-ultra.kiln and its .bak from kiln/mods. If setup installed Kiln and no other mods need it, run the saved kilnctl program with `bundle uninstall --dir "<Enshrouded folder>" --real` before removing the launcher directory. Keep saves and other mods.

## Development

Use Python 3.12. All gameplay features belong under one mod ID. Add declarative rules in mod/content. When a feature needs code, build a Kiln SDK assembly, declare its entry in the same manifest and include its output in the package. Review client requirements before shipping multiplayer changes. Only put public, redistributable files in mod/.

- Run `python -m unittest discover -s tests -v` for the offline fixture tests.
- Run `python deploy/build.py 1` for dist/enshrouded-ultra.kiln and dist/latest.json. The build number becomes the preview suffix.
- GitHub Actions tests Windows and Linux, checks the Deck entry and builds the Windows executable. Use **Actions > Ultra preview > Run workflow** on main for an explicit release, or include `[publish preview]` in the main push's final commit message. Installer CI refreshes bootstrap assets without replacing an existing reviewed runtime package or its release metadata. The final mod package is built and audited from a private staging workspace, then the publisher uploads the reviewed package and latest.json separately. The release uses the built-in Actions token.
- Before inviting players, test both installers against real Steam clients. Confirm a first launch, a second build, an offline launch and uninstall. Check that the original Steam command and controller input survive on Deck.
