# Build Instructions — Project → Playable `.bussidmod`

Follow these in order. Steps 1–7 use only stock Unity (no BUSSID SDK needed
yet). Step 8 onward needs the BUSSID Mod Tools.

## 1. Install Unity
Install the Unity Editor version currently recommended by BUSSID's official
Mod Tools documentation. Open this project folder (`ExtremeMountainOffroad_BUSSID/`)
via Unity Hub → Open → select the folder. Unity will import all `.obj`
meshes and generate `ProjectSettings/` automatically on first open.

## 2. Apply mobile-friendly project settings
Follow `ProjectSettings/README_ProjectSettings.md` (Quality level, Android
Player Settings, physics layers).

## 3–5. Run the one-click build
Materials and prefabs are no longer manual steps — `CreateMaterials.cs` and
`CreatePrefabs.cs` do them automatically. Just run:

Menu: **Tools > Extreme Mountain Offroad > 0. BUILD FULL MAP (all steps)**

This runs, in order:
1. `CreateMaterials.cs` — reads `Assets/Materials/materials_spec.json` and
   creates/updates all 10 `.mat` assets (shader auto-selected for whatever
   render pipeline this Unity project uses — URP or Built-in — with the
   exact base color specified for each).
2. `CreatePrefabs.cs` — imports each `.obj` in `Assets/Meshes/`, assigns
   the matching material from step 1, strips any importer-added colliders
   (the real gameplay collider is applied per-instance in step 4), and
   saves it as `Assets/Prefabs/<name>.prefab`, named **exactly** as
   `scatter_objects.json` expects:
   ```
   tree_pine_lowpoly
   rock_boulder_lowpoly_A
   rock_boulder_lowpoly_B
   cliff_chunk_lowpoly
   village_hut_lowpoly
   village_hut_lowpoly_small
   bridge_wood_lowpoly
   checkpoint_arch_lowpoly
   ```
   Note: every mesh has a single material slot (see each `.mtl`), so each
   prefab gets one material even though `materials_spec.json` describes a
   couple of meshes (tree, hut) in terms of two conceptual materials —
   `CreatePrefabs.cs`'s header comment explains the exact mapping used and
   how to extend it if you later split those meshes into submeshes.
3. `BuildMountainTerrain.cs` — imports `heightmap.raw`, creates the Terrain
   GameObject at the correct world size/position with mobile-optimized
   settings.
4. `PlaceRouteObjects.cs` — instantiates all 468 scatter objects (trees,
   rocks, cliff chunks, village huts, the bridge, checkpoint arches) from
   `scatter_objects.json` using the prefabs from step 2, applying the
   specified collider type to each.
5. `GenerateCheckpoints.cs` — creates the `START`, `CP1`–`CP5`, `FINISH`
   trigger volumes with `CheckpointTrigger.cs` attached.

`BuildFullMap.cs` then adds the `MapMetadata` object, a single
non-shadow-casting Directional Light (mobile-friendly, added automatically —
no manual step needed for this), and saves the scene.

Each of steps 1–5 is also its own menu item (`1.` through `5.`) if you want
to run them individually or re-run just one after fixing something. All are
safe to re-run repeatedly — materials/prefabs get updated in place, and
scatter objects/checkpoints are additive (re-running before clearing the
scene will duplicate them, so undo or clear the `ExtremeMountainOffroad_*`
containers before re-running steps 4–5 if you're iterating).

Check the Console for each step's summary log, including any "missing" /
"skipped" counts:
- If step 2 logs missing materials, run step 1 first, then re-run step 2.
- If step 4 logs skipped objects, run steps 1–2 first, then re-run step 4.

## 6. Paint the terrain textures
Select the `MountainTerrain` GameObject → Terrain component → Paint
Texture. Add the 3 terrain layer materials created in step 1
(`mat_dirt_road`, `mat_rock_cliff`, `mat_grass_mountain`) and paint:
- Dirt road material along the drivable corridor (reference
  `Assets/Data/route_path.json` / `Docs/route_topdown.png` for the exact
  path)
- Rock material on cliff/ridge/hairpin segments
- Grass material near the valley/village/river areas

## 7. Add the player vehicle
`BuildFullMap.cs` already added a mobile-friendly Directional Light (shadows
off) for you — no manual lighting step needed.
- Import a BUSSID-compatible bus/vehicle prefab (from BUSSID Mod Tools
  sample content) at the `START` checkpoint position, facing the route's
  initial heading (see `route_path.json` point 0's heading). Tag it
  `Player` so `CheckpointTrigger.cs` fires, or adapt the tag check in that
  script to whatever player-identification method your BUSSID Mod Tools
  version uses.
- Test drive in the Unity Editor Play mode first — you should be able to
  drive the full 14 km, pass all 5 checkpoints in order, cross the river,
  pass through the village, and reach the finish.

## 8. BUSSID Mod Tools export (the step outside this environment)
Install and open the official **BUSSID Mod Tools / Mod Editor**. Follow its
current documentation to:
- Point it at this Unity project / scene
- Configure the map's manifest (name, ID, author — values are pre-filled
  as a reference in `BUSSIDMapMetadata.cs` on the `MapMetadata` GameObject)
- Run its export/build command to produce the `.bussidmod` file

The exact menu names and steps here depend on the BUSSID Mod Tools version
you install — refer to BUSSID's official modding documentation or
community resources for the current process, since this tool and its API
change between game updates.

## 9. Test before distributing
Install the resulting `.bussidmod` in an actual BUSSID installation
(Android device or compatible emulator) and drive the full route. Confirm:
- [ ] Map loads without errors
- [ ] Terrain and all scenery render correctly
- [ ] All 5 checkpoints + start + finish trigger correctly in order
- [ ] Frame rate is acceptable on a representative low/mid-range Android
      device
- [ ] No fall-through-terrain or collider gaps, especially at hairpins and
      the river crossing

Only after this step should the map be called "playable."
