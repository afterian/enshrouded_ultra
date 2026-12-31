# Amber Press development lab

**Status** — Development only. Do not run the public installer to test this branch. The installer preview and the station candidate share an ID. The preview has no station, so an automatic downgrade while a test world is open could remove custom content. Never open an existing world in this lab.

## What the proof does

Six logs at the workbench make a placeable Amber Press. Place it on the floor in a flame base. Put two twigs and one resin in its eight-slot inventory. It should produce one Amber Seal in 12 seconds at normal world speed. The press uses a dedicated production workshop based on the drying rack. Kiln's [station rules](https://github.com/Kiln-Team/kiln/blob/v0.2.0-dev.33.47/docs/kiln/modding/world-blocks.md) retain the starter collision. The GLB doesn't supply physics. Compare all four sides, cursor selection and footprint in game before accepting the art.

The game owns the placed station, inventory and production timer. The C# entry point checks host runtime and save-service availability on join. A world-specific config setting, LogProof, controls a separate diagnostic token and join count under WorldData key `settlement`. Schema 1 accepts fresh, matching or staged data. When the sidecar is older than the world or the schema is unknown, the diagnostic refuses to change it. This is not a lock on the game's own workshop. Keep the mod ID, block keys, workshop and model GUID stable through updates.

## Isolated build

Use Python 3.12, .NET 10, Blender 4.0+ and the [Kiln release](https://github.com/Kiln-Team/kiln/releases/tag/v0.2.0-dev.33.47) matching the installer. Install the author CLI named kiln on PATH for game cooking. The separate kilnctl program installs the loader. For standalone export, launch a new background process from the repo root. Do not run the exporter on an open file.

```powershell
blender --background --factory-startup --python-exit-code 1 --python art/export.py
python -m pip install jsonschema
python art/check.py
python -m unittest discover -s tests -v
dotnet run --project tests/Proof -c Release
python deploy/verify_runtime.py
python deploy/phase1.py 100
```

The exporter works in metres, with the pivot at floor center. It triangulates before tangent generation and creates near and far GLBs, five PBR materials, UVs and transparent icons. The checker verifies the matching Kiln block schema, model GUID, LOD ordering, attributes, budgets, vertical bounds and icon headers. For a new model, replace the geometry function, assign a new fixed GUID in both the block and cook step, adjust the expected bounds and file list, and preserve the old identity for existing placements.

The last two commands install and remove the real runtime in a temporary fixture and test two SDK packages in disposable folders. No game runs. The CI package has source geometry only. It must pass an author cook before use with a game.

## Cook against a copied game

Close the client and complete Steam downloads. The first step needs enough space for a full independent copy plus 3 GiB. It refuses an existing lab, links, incomplete downloads, existing loaders and unlisted Steam builds. It does not change the original installation, Steam configuration or user saves. Keep the ignored .lab folder private.

```powershell
python deploy/lab.py stage
python deploy/lab.py first --number 100
```

The lab records the build and executable digest in .lab/client.json. A Steam build in the list is only a preflight check. Confirm the loader's verdict at startup. The first cook produces the portable assets/assets.json and blocks/*.materials.json. Inspect and keep those portable definitions when promoting the build. Exclude assets/cooked, the client copy, logs and all game-derived bytes. The installed package cook must succeed and a second check must be current. See [Kiln cooking](https://github.com/Kiln-Team/kiln/blob/v0.2.0-dev.33.47/docs/kiln/modding/cooking.md).

## Live acceptance record

Copying the executable alone does not isolate Steam saves. Use a dedicated test account/profile with no existing saves or cloud sync and a new disposable world. Make sure the process actually runs .lab/client/enshrouded.exe. If Steam redirects to the normal install or production worlds appear, exit before loading. The script intentionally never launches the game.

1. Confirm the loader build, API, Ultra version, package digest and both block definitions in the logs. Record the diagnostic token. Confirm the press icon, new model, lighting, placement ghost, collision and far LOD. A stock drying rack is a failed cook.
2. Produce one seal and leave it inside. Save, close fully, relaunch the same isolated client and load the same world. Verify the same token, higher join count, exact placement and one seal. Leave a second craft running and record the input counts.
3. Close fully, preserve the disposable world and matching Kiln data together, then run `python deploy/lab.py second`. Confirm the new digest, successful cook and previous package backup. Reload with the new version. Verify the same token, the saved seal and exactly one additional output after the second craft completes. Check another new world starts empty with a different token.
4. Join with a second client using the identical package. Race two withdrawals of a single seal, disconnect and reconnect, then save and restart. Require exactly one successful withdrawal and no duplicate inputs. Test a mismatched client separately. Stop on divergent results.
5. Test actual Windows and Deck Steam launches, offline startup, interrupted update, rollback and uninstall. On Deck also test the SD library, Proton override, controller input and return to Gaming Mode. Always restore a matching package and disposable save together.

## Deployment boundary

Keep one canonical SDK package for all platforms. Separate OS builds can differ byte for byte. Use the same package and latest.json for both. The existing test-latest preview workflow still builds mod/, while the branch workflow produces test artifacts only. Promotion requires the portable cook outputs, a player-side cook at installation and after updates, and live smoke results. The direct Steam wrapper currently lacks Kiln launcher's automatic model cooking. Do not point the public feed at CI's uncooked station packages. A production update must retain a working package on cook failure. No player needs the .NET SDK or Blender.

See [test results](results.md) and the [implementation roadmap](roadmap.md).
