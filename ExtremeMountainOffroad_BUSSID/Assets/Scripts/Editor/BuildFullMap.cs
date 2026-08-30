// BuildFullMap.cs
// -----------------------------------------------------------------------
// Extreme Mountain Offroad - one-click scene assembly.
//
// Runs, in order:
//   1. CreateMaterials.CreateAll()          - creates the 10 .mat assets
//   2. CreatePrefabs.CreateAll()            - creates the 8 mesh prefabs
//   3. BuildMountainTerrain.BuildTerrain()  - imports the heightmap
//   4. PlaceRouteObjects.PlaceObjects()     - scatters 468 objects (incl. bridge)
//   5. GenerateCheckpoints.Generate()       - START/CP1-5/FINISH triggers
// Then adds map metadata + a mobile-friendly light, and saves the scene.
//
// Steps 1-2 used to be manual (see BUILD_INSTRUCTIONS.md history); they are
// now automated here, so running this one menu command from a freshly
// opened project (no prefabs, no materials yet) produces a fully scattered,
// fully triggered scene with no other prerequisite steps.
//
// Still NOT automated here (needs assets/tools this environment doesn't
// have - see README.md "Remaining build step"):
//   - Painting the 3 terrain texture layers (needs manual paint pass or a
//     real tiling texture set; materials_spec.json documents the 3 layer
//     materials to use).
//   - Importing a BUSSID vehicle/player prefab (needs the BUSSID Mod
//     Tools sample content, tagged "Player").
//   - Exporting the final .bussidmod (needs BUSSID's own Mod Tools).
//
// USAGE: Tools > Extreme Mountain Offroad > 0. BUILD FULL MAP (all steps)
// -----------------------------------------------------------------------
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;

public class BuildFullMap : MonoBehaviour
{
    [MenuItem("Tools/Extreme Mountain Offroad/0. BUILD FULL MAP (all steps)")]
    public static void BuildAll()
    {
        Debug.Log("[ExtremeMountainOffroad] Starting full map build...");

        CreateMaterials.CreateAll();
        CreatePrefabs.CreateAll();
        BuildMountainTerrain.BuildTerrain();
        PlaceRouteObjects.PlaceObjects();
        GenerateCheckpoints.Generate();

        GameObject metaHolder = GameObject.Find("MapMetadata");
        if (metaHolder == null)
        {
            metaHolder = new GameObject("MapMetadata");
            metaHolder.AddComponent<BUSSIDMapMetadata>();
        }

        EnsureMobileDirectionalLight();

        EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
        EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());

        Debug.Log("[ExtremeMountainOffroad] Full map build complete. " +
                  "Remaining manual steps: paint terrain textures, add a " +
                  "BUSSID vehicle prefab tagged 'Player', then export via " +
                  "BUSSID Mod Tools (see BUILD_INSTRUCTIONS.md steps 6-9).");
    }

    // A single non-shadow-casting directional light needs no external
    // assets and matches the mobile-optimization goals documented in
    // ProjectSettings/README_ProjectSettings.md and materials_spec.json,
    // so - unlike the vehicle prefab - it's safe to create automatically.
    private static void EnsureMobileDirectionalLight()
    {
        // FindObjectOfType (not FindFirstObjectByType) for compatibility with
        // Unity 2019.4 LTS, the minimum version this project targets.
        Light existing = Object.FindObjectOfType<Light>();
        if (existing != null && existing.type == LightType.Directional) return;

        GameObject lightObj = new GameObject("Directional Light");
        Light light = lightObj.AddComponent<Light>();
        light.type = LightType.Directional;
        light.shadows = LightShadows.None; // mobile perf, matches terrain.shadowCastingMode = Off
        light.intensity = 1.0f;
        lightObj.transform.rotation = Quaternion.Euler(50f, -30f, 0f);
    }
}
