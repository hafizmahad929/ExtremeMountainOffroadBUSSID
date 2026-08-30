// GenerateCheckpoints.cs
// -----------------------------------------------------------------------
// Extreme Mountain Offroad - Unity Editor build tool (step 3).
//
// Reads Assets/Data/checkpoints.json and creates:
//   - 1x START trigger volume
//   - 5x CP1..CP5 trigger volumes (in order)
//   - 1x FINISH trigger volume
// Each is a simple sphere trigger collider with the runtime CheckpointTrigger
// component attached (see Assets/Scripts/Runtime/CheckpointTrigger.cs), which
// is what BUSSID's map checkpoint system / a custom race-logic script hooks
// into. Ordering is enforced by the "order" field so BUSSID/your game logic
// can require CP1 before CP2, etc.
//
// USAGE: Tools > Extreme Mountain Offroad > 5. Generate Checkpoints
// -----------------------------------------------------------------------
using UnityEngine;
using UnityEditor;
using System.IO;
using System.Collections.Generic;

public class GenerateCheckpoints : MonoBehaviour
{
    private const string CheckpointJsonPath = "Assets/Data/checkpoints.json";

    [System.Serializable] private class Vec3 { public float x, y, z; }
    [System.Serializable]
    private class CheckpointEntry
    {
        public string id;
        public int index;
        public string segment;
        public Vec3 position;
        public float trigger_radius_m;
    }
    [System.Serializable]
    private class CheckpointFile
    {
        public string map_name;
        public List<CheckpointEntry> checkpoints;
    }

    [MenuItem("Tools/Extreme Mountain Offroad/5. Generate Checkpoints")]
    public static void Generate()
    {
        string json = File.ReadAllText(CheckpointJsonPath);
        CheckpointFile data = JsonUtility.FromJson<CheckpointFile>(json);

        GameObject root = GameObject.Find("ExtremeMountainOffroad_Checkpoints");
        if (root == null) root = new GameObject("ExtremeMountainOffroad_Checkpoints");

        int order = 0;
        foreach (var cp in data.checkpoints)
        {
            GameObject go = new GameObject($"Checkpoint_{cp.id}");
            go.transform.parent = root.transform;
            go.transform.position = new Vector3(cp.position.x, cp.position.y + 1.5f, cp.position.z);

            SphereCollider trigger = go.AddComponent<SphereCollider>();
            trigger.isTrigger = true;
            trigger.radius = cp.trigger_radius_m > 0 ? cp.trigger_radius_m : 12f;

            CheckpointTrigger logic = go.AddComponent<CheckpointTrigger>();
            logic.checkpointId = cp.id;
            logic.order = order;
            logic.isStart = cp.id == "START";
            logic.isFinish = cp.id == "FINISH";

            order++;
        }

        Debug.Log($"[ExtremeMountainOffroad] Generated {data.checkpoints.Count} checkpoint volumes " +
                  "(START + 5 checkpoints + FINISH).");
    }
}
