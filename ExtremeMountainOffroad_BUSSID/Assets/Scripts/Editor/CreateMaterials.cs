// CreateMaterials.cs
// -----------------------------------------------------------------------
// Extreme Mountain Offroad - Unity Editor build tool (step 1).
//
// This replaces the old manual instruction ("Assets > Create > Material,
// 10 times, by hand") with an automated step: it reads
// Assets/Materials/materials_spec.json and creates/updates a real .mat
// asset for every entry, using only stock Unity APIs (no textures are
// authored here - base_color is set as a flat Albedo/Base Color, exactly
// as materials_spec.json specifies. Real tiling textures can be dropped
// onto these materials later without breaking anything downstream).
//
// Render pipeline handling: this project ships with no ProjectSettings/
// (Unity generates that on first open), so the active pipeline isn't known
// until then. This script detects it at run time via
// GraphicsSettings.currentRenderPipeline and picks a shader that exists in
// that pipeline, falling back sensibly if a shader name isn't found:
//   URP active      -> "Universal Render Pipeline/Simple Lit" (or "/Lit")
//   Built-in RP     -> "Mobile/Diffuse" (or "Standard")
//
// USAGE: Tools > Extreme Mountain Offroad > 1. Create Materials
// -----------------------------------------------------------------------
using UnityEngine;
using UnityEngine.Rendering; // GraphicsSettings.currentRenderPipeline
using UnityEditor;
using System.IO;
using System.Collections.Generic;

public class CreateMaterials : MonoBehaviour
{
    private const string SpecPath = "Assets/Materials/materials_spec.json";
    private const string MaterialFolder = "Assets/Materials";

    [System.Serializable]
    private class MaterialEntry
    {
        public string name;
        public string base_color;
        public string usage;
        public string notes;
    }

    [System.Serializable]
    private class MaterialsFile
    {
        public List<MaterialEntry> materials;
    }

    [MenuItem("Tools/Extreme Mountain Offroad/1. Create Materials")]
    public static void CreateAll()
    {
        if (!File.Exists(SpecPath))
        {
            Debug.LogError($"[ExtremeMountainOffroad] Materials spec not found at {SpecPath}");
            return;
        }

        string json = File.ReadAllText(SpecPath);
        MaterialsFile data = JsonUtility.FromJson<MaterialsFile>(json);

        if (data == null || data.materials == null || data.materials.Count == 0)
        {
            Debug.LogError("[ExtremeMountainOffroad] materials_spec.json parsed but contained no materials.");
            return;
        }

        if (!AssetDatabase.IsValidFolder(MaterialFolder))
            AssetDatabase.CreateFolder("Assets", "Materials");

        Shader shader = PickShader();
        if (shader == null)
        {
            Debug.LogError("[ExtremeMountainOffroad] No usable shader found (tried URP Simple Lit/Lit, " +
                            "Mobile/Diffuse, Standard). Materials will not be created. " +
                            "Make sure a render pipeline is set up in this Unity project.");
            return;
        }

        int created = 0, updated = 0, colorParseFailed = 0;
        foreach (var entry in data.materials)
        {
            if (string.IsNullOrEmpty(entry.name))
            {
                Debug.LogWarning("[ExtremeMountainOffroad] Skipping a materials_spec.json entry with no name.");
                continue;
            }

            if (!ColorUtility.TryParseHtmlString(entry.base_color, out Color color))
            {
                Debug.LogWarning($"[ExtremeMountainOffroad] Could not parse base_color '{entry.base_color}' " +
                                  $"for material '{entry.name}'; using magenta so the error is obvious in-scene.");
                color = Color.magenta;
                colorParseFailed++;
            }

            string matPath = $"{MaterialFolder}/{entry.name}.mat";
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
            bool existedBefore = mat != null;

            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, matPath);
            }
            else if (mat.shader != shader)
            {
                mat.shader = shader;
            }

            ApplyColor(mat, color);

            // Checkpoint markers should read clearly from a distance / at night.
            if (entry.name == "mat_checkpoint_marker" && mat.HasProperty("_EmissionColor"))
            {
                mat.EnableKeyword("_EMISSION");
                mat.SetColor("_EmissionColor", color * 1.5f);
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }

            EditorUtility.SetDirty(mat);

            if (existedBefore) updated++; else created++;
        }

        AssetDatabase.SaveAssets();
        Debug.Log($"[ExtremeMountainOffroad] Materials: {created} created, {updated} updated, " +
                  $"using shader '{shader.name}'" +
                  (colorParseFailed > 0 ? $", {colorParseFailed} color(s) failed to parse (see warnings above)." : "."));
    }

    private static void ApplyColor(Material mat, Color color)
    {
        if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
        if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
    }

    private static Shader PickShader()
    {
        bool usingScriptablePipeline = GraphicsSettings.currentRenderPipeline != null;

        if (usingScriptablePipeline)
        {
            Shader urpSimple = Shader.Find("Universal Render Pipeline/Simple Lit");
            if (urpSimple != null) return urpSimple;

            Shader urpLit = Shader.Find("Universal Render Pipeline/Lit");
            if (urpLit != null) return urpLit;
        }

        Shader mobileDiffuse = Shader.Find("Mobile/Diffuse");
        if (mobileDiffuse != null) return mobileDiffuse;

        Shader standard = Shader.Find("Standard");
        if (standard != null) return standard;

        // Last-resort fallback so the project never fails to build for lack
        // of a shader - the built-in "Diffuse" ships with every Unity RP.
        return Shader.Find("Diffuse");
    }
}
