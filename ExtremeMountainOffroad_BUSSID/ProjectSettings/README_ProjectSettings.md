# ProjectSettings

Unity's `ProjectSettings/` folder (QualitySettings.asset, GraphicsSettings.asset,
ProjectSettings.asset, etc.) is generated and versioned by the Unity Editor
itself the moment you create or open a project — these are internal
serialized Editor assets tied to a specific Unity version, and are not safe
to hand-author outside Unity. They will be created automatically when you
open this project folder as a Unity project for the first time.

**Recommended settings to apply once the project is open** (Edit > Project
Settings), to match the mobile/Android optimization goal of this map:

- **Quality**: duplicate the "Medium" quality level, rename to
  `BUSSID_Mobile`, set as the only/default level:
  - Shadows: Disable, or "Hard Shadows Only" at very short distance
  - Anti Aliasing: Disabled or 2x max
  - Texture Quality: Full Res (textures should already be small/compressed)
  - VSync: Don't Sync (BUSSID/mobile driver manages this)
- **Player Settings > Android**:
  - Minimum API Level: match current BUSSID Mod Tools requirement
  - Scripting Backend: IL2CPP
  - Target Architectures: ARM64 (ARMv7 optional for older devices)
  - Graphics APIs: OpenGLES3 / Vulkan per current BUSSID Mod Tools guidance
- **Physics**:
  - Default Solver Iterations: keep default (6); this map does not need
    higher precision physics
  - Layer collision matrix: put scenery (trees/rocks/cliffs) on a
    `Scenery` layer that does not collide with itself, only with the
    vehicle layer, to reduce physics overhead from the ~460 scattered props

This project intentionally ships with `Assets/`, `Tools/`, and data/scripts
only — opening it in Unity for the first time will regenerate a valid
`ProjectSettings/` folder automatically.
