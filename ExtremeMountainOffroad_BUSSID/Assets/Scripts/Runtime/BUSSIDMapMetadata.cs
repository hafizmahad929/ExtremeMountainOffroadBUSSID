// BUSSIDMapMetadata.cs
// -----------------------------------------------------------------------
// Extreme Mountain Offroad - map metadata holder.
//
// A plain data component to keep the map's identifying info attached to the
// scene, mirroring what the BUSSID Mod Tools / mod.json (or equivalent
// manifest the current Mod Editor version requires) will need at export
// time. Fill in / copy these values into the actual BUSSID Mod Tools export
// dialog or manifest file - this component does not by itself produce a
// .bussidmod file (see README.md "Remaining Build Step").
// -----------------------------------------------------------------------
using UnityEngine;

public class BUSSIDMapMetadata : MonoBehaviour
{
    [Header("Map Identity")]
    public string mapName = "Extreme Mountain Offroad";
    public string mapId = "extreme_mountain_offroad";
    public string author = "";
    public string version = "1.0.0";

    [Header("Route Facts (from Tools/generate_route.py output)")]
    public float routeLengthKm = 14.0f;
    public int checkpointCount = 5;
    public string terrainType = "Dirt / off-road mountain";

    [Header("Mobile Optimization Notes")]
    [TextArea(3, 8)]
    public string optimizationNotes =
        "Terrain: heightmapPixelError=20, basemapDistance=500, shadows off.\n" +
        "Colliders: capsule (trees), sphere (small rocks), box (huts/arches/bridge),\n" +
        "mesh_simple convex (cliff chunks only, ~57 instances).\n" +
        "All scenery meshes are 14-90 triangles each - see Assets/Meshes/*.obj.\n" +
        "Recommended: bake lighting or use a single mobile-friendly directional\n" +
        "light with no real-time shadows; combine static meshes with Unity's\n" +
        "static batching where the target BUSSID SDK/Unity version supports it.";
}
