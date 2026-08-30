// BuildMountainTerrain.cs
// -----------------------------------------------------------------------
// Extreme Mountain Offroad - Unity Editor build tool.
//
// This is the bridge between the procedurally-generated project data
// (Assets/Terrain/heightmap.raw, Assets/Data/*.json) and an actual Unity
// Terrain + GameObject hierarchy that BUSSID's Mod Tools can then export.
//
// USAGE (inside Unity Editor, with this project opened):
//   Menu: Tools > Extreme Mountain Offroad > 1. Create Materials
//   Menu: Tools > Extreme Mountain Offroad > 2. Create Prefabs From Meshes
//   Menu: Tools > Extreme Mountain Offroad > 3. Build Terrain From Heightmap
//   Menu: Tools > Extreme Mountain Offroad > 4. Place Route & Scatter Objects
//   Menu: Tools > Extreme Mountain Offroad > 5. Generate Checkpoints
//   (see CreateMaterials.cs, CreatePrefabs.cs, PlaceRouteObjects.cs and
//   GenerateCheckpoints.cs for steps 1, 2, 4 & 5 - or just run
//   "0. BUILD FULL MAP (all steps)" from BuildFullMap.cs, which runs all
//   five of these in the correct order.)
//
// REQUIREMENTS:
//   - Unity Editor (2019.4 LTS or newer recommended - matches common BUSSID
//     modding Unity versions; verify against the current BUSSID Mod Tools
//     documentation before final build)
//   - This script only uses stock UnityEngine/UnityEditor APIs - no BUSSID
//     SDK dependency is required to run this step. The BUSSID SDK is only
//     needed for the final "export .bussidmod" step (see README.md).
// -----------------------------------------------------------------------
using UnityEngine;
using UnityEditor;
using System.IO;

public class BuildMountainTerrain : MonoBehaviour
{
    private const string HeightmapRawPath = "Assets/Terrain/heightmap.raw";
    private const string TerrainConfigPath = "Assets/Terrain/terrain_config.json";
    private const int HeightmapResolution = 1025;

    [System.Serializable]
    private class TerrainSize { public float width_m; public float length_m; public float height_m; }
    [System.Serializable]
    private class WorldBounds { public float min_x, max_x, min_z, max_z, min_y, max_y; }
    [System.Serializable]
    private class Offset { public float x, y, z; }
    [System.Serializable]
    private class TerrainConfig
    {
        public int heightmap_resolution;
        public TerrainSize unity_terrain_size;
        public WorldBounds world_bounds;
        public Offset terrain_position_offset;
    }

    [MenuItem("Tools/Extreme Mountain Offroad/3. Build Terrain From Heightmap")]
    public static void BuildTerrain()
    {
        string configJson = File.ReadAllText(TerrainConfigPath);
        TerrainConfig cfg = JsonUtility.FromJson<TerrainConfig>(configJson);

        // 1. Load raw 16-bit heightmap
        byte[] raw = File.ReadAllBytes(HeightmapRawPath);
        int res = cfg.heightmap_resolution > 0 ? cfg.heightmap_resolution : HeightmapResolution;
        float[,] heights = new float[res, res];
        int idx = 0;
        for (int y = 0; y < res; y++)
        {
            for (int x = 0; x < res; x++)
            {
                ushort v = (ushort)(raw[idx] | (raw[idx + 1] << 8)); // little-endian
                idx += 2;
                heights[y, x] = v / 65535f;
            }
        }

        // 2. Create TerrainData
        TerrainData terrainData = new TerrainData();
        terrainData.heightmapResolution = res;
        terrainData.size = new Vector3(cfg.unity_terrain_size.width_m,
                                        cfg.unity_terrain_size.height_m,
                                        cfg.unity_terrain_size.length_m);
        terrainData.SetHeights(0, 0, heights);

        // Mobile-friendly terrain settings (low-poly / performance oriented)
        terrainData.baseMapResolution = 512;
        terrainData.SetDetailResolution(512, 16);

        string ttDataPath = "Assets/Terrain/ExtremeMountainOffroad_TerrainData.asset";
        AssetDatabase.CreateAsset(terrainData, ttDataPath);

        GameObject terrainObj = Terrain.CreateTerrainGameObject(terrainData);
        terrainObj.name = "MountainTerrain";
        terrainObj.transform.position = new Vector3(cfg.terrain_position_offset.x,
                                                      cfg.terrain_position_offset.y,
                                                      cfg.terrain_position_offset.z);

        Terrain terrain = terrainObj.GetComponent<Terrain>();
        terrain.heightmapPixelError = 20;      // higher = cheaper on mobile
        terrain.basemapDistance = 500f;
        terrain.treeDistance = 400f;
        terrain.detailObjectDistance = 150f;
        terrain.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; // Android perf

        // Simple terrain collider (built-in TerrainCollider is heightfield-based,
        // which is the cheapest possible collider for a terrain this size)
        TerrainCollider collider = terrainObj.GetComponent<TerrainCollider>();
        if (collider == null) collider = terrainObj.AddComponent<TerrainCollider>();
        collider.terrainData = terrainData;

        AssetDatabase.SaveAssets();
        Debug.Log($"[ExtremeMountainOffroad] Terrain built: {res}x{res}, size {terrainData.size}");
    }
}
