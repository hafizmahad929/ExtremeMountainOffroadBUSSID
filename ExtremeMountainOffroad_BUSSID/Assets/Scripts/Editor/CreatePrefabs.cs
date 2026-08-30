// CreatePrefabs.cs
// -----------------------------------------------------------------------
// Extreme Mountain Offroad - Unity Editor build tool (step 2).
//
// This replaces the old manual instruction ("drag each .obj into the
// scene, assign a material, drag it into Assets/Prefabs, repeat 8 times")
// with an automated step: for every mesh listed in MeshToMaterialMap it
// imports Assets/Meshes/<name>.obj, instantiates it, assigns the matching
// Material asset from Assets/Materials (created by CreateMaterials.cs /
// step 1), strips any importer-generated colliders, and saves the result
// as Assets/Prefabs/<name>.prefab - named EXACTLY as scatter_objects.json
// expects, since PlaceRouteObjects.cs (step 4) looks prefabs up by name.
//
// WHY ONE MATERIAL PER PREFAB:
// Every .obj in Assets/Meshes/ is a single mesh with a single material
// slot named "default" (see the matching .mtl - Tools/generate_lowpoly_meshes.py
// intentionally emits flat, single-material low-poly meshes). materials_spec.json
// describes a couple of meshes (the tree, the hut) in terms of two
// conceptual materials each (foliage/trunk, wall/roof), but since the
// underlying geometry has no second submesh to receive a second material,
// this script assigns the single most visually-dominant material to each
// prefab rather than inventing geometry that doesn't exist in the source
// assets. If finer materials are wanted later, split the mesh into
// per-part submeshes in Tools/generate_lowpoly_meshes.py and extend the
// map below with an array of materials per prefab.
//
// PRE-REQUISITE: run "1. Create Materials" first so the .mat assets this
// script assigns already exist (safe to run this step first anyway - any
// prefab whose material is still missing just gets flagged in the log and
// keeps its default imported material; re-run this step after step 1 to
// pick the real material up).
//
// USAGE: Tools > Extreme Mountain Offroad > 2. Create Prefabs From Meshes
// -----------------------------------------------------------------------
using UnityEngine;
using UnityEditor;

public class CreatePrefabs : MonoBehaviour
{
    private const string MeshFolder = "Assets/Meshes";
    private const string PrefabFolder = "Assets/Prefabs";
    private const string MaterialFolder = "Assets/Materials";

    // Every prefab name here MUST exactly match a "prefab" value used in
    // Assets/Data/scatter_objects.json, and an .obj/.mtl pair in
    // Assets/Meshes/, or PlaceRouteObjects.cs will skip those objects.
    private static readonly (string mesh, string material)[] MeshToMaterialMap = new (string, string)[]
    {
        ("tree_pine_lowpoly",          "mat_tree_foliage"),
        ("rock_boulder_lowpoly_A",     "mat_rock_cliff"),
        ("rock_boulder_lowpoly_B",     "mat_rock_cliff"),
        ("cliff_chunk_lowpoly",        "mat_rock_cliff"),
        ("village_hut_lowpoly",        "mat_hut_wall"),
        ("village_hut_lowpoly_small",  "mat_hut_wall"),
        ("bridge_wood_lowpoly",        "mat_bridge_wood"),
        ("checkpoint_arch_lowpoly",    "mat_checkpoint_marker"),
    };

    [MenuItem("Tools/Extreme Mountain Offroad/2. Create Prefabs From Meshes")]
    public static void CreateAll()
    {
        if (!AssetDatabase.IsValidFolder(PrefabFolder))
            AssetDatabase.CreateFolder("Assets", "Prefabs");

        int created = 0, updated = 0, missingMesh = 0, missingMaterial = 0;

        foreach (var (meshName, materialName) in MeshToMaterialMap)
        {
            string objPath = $"{MeshFolder}/{meshName}.obj";

            // Force a (re)import so a freshly-added/changed .obj is picked
            // up even if the AssetDatabase hasn't noticed it yet this session.
            AssetDatabase.ImportAsset(objPath, ImportAssetOptions.ForceUpdate);
            GameObject model = AssetDatabase.LoadAssetAtPath<GameObject>(objPath);

            if (model == null)
            {
                Debug.LogError($"[ExtremeMountainOffroad] Could not load mesh '{objPath}' " +
                                $"(is it present in Assets/Meshes/ and did it import cleanly?). " +
                                $"Skipping {meshName}.prefab.");
                missingMesh++;
                continue;
            }

            GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(model);
            instance.name = meshName;

            MeshRenderer renderer = instance.GetComponent<MeshRenderer>();
            if (renderer == null) renderer = instance.GetComponentInChildren<MeshRenderer>();

            if (renderer == null)
            {
                Debug.LogError($"[ExtremeMountainOffroad] '{objPath}' imported with no MeshRenderer " +
                                $"anywhere in its hierarchy - skipping {meshName}.prefab.");
                Object.DestroyImmediate(instance);
                missingMesh++;
                continue;
            }

            string matPath = $"{MaterialFolder}/{materialName}.mat";
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
            if (mat == null)
            {
                Debug.LogWarning($"[ExtremeMountainOffroad] Material '{materialName}' not found at " +
                                  $"'{matPath}'. Run '1. Create Materials' first, then re-run this step - " +
                                  $"{meshName}.prefab was saved with its default imported material for now.");
                missingMaterial++;
            }
            else
            {
                renderer.sharedMaterial = mat;
            }

            // PlaceRouteObjects.cs assigns the real gameplay collider per
            // instance at placement time (capsule/sphere/box/mesh_simple
            // per scatter_objects.json), so the prefab itself should carry
            // no collider - strip anything the model importer may have added.
            foreach (Collider c in instance.GetComponentsInChildren<Collider>())
                Object.DestroyImmediate(c);

            string prefabPath = $"{PrefabFolder}/{meshName}.prefab";
            bool existedBefore = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath) != null;

            GameObject savedPrefab = PrefabUtility.SaveAsPrefabAsset(instance, prefabPath, out bool success);
            Object.DestroyImmediate(instance);

            if (!success || savedPrefab == null)
            {
                Debug.LogError($"[ExtremeMountainOffroad] Failed to save prefab at '{prefabPath}'.");
                continue;
            }

            if (existedBefore) updated++; else created++;
        }

        AssetDatabase.SaveAssets();
        Debug.Log($"[ExtremeMountainOffroad] Prefabs: {created} created, {updated} updated, " +
                  $"{missingMesh} mesh error(s), {missingMaterial} missing material(s) " +
                  "(missing materials just mean re-run '1. Create Materials' then this step again).");
    }
}
