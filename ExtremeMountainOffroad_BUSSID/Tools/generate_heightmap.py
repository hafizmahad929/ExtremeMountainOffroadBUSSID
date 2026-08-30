"""
Extreme Mountain Offroad - Terrain Heightmap Generator

Builds a Unity-terrain-compatible heightmap that:
 - Follows the route's elevation profile (from route_path.json) so the road
   sits naturally on the terrain.
 - Rises into rocky ridgelines / cliffs on either side of the road.
 - Carves a river channel through the "river_crossing" segment.
 - Flattens a pad around the "village_road" segment for buildings.
 - Adds fractal noise for natural mountain roughness (low-poly friendly:
   noise is mild so decimated/low-poly meshes built from it still read as
   mountain terrain, not jagged noise).

Outputs:
  Assets/Terrain/heightmap.png   (16-bit grayscale, RES x RES, for reference/preview)
  Assets/Terrain/heightmap.raw   (16-bit little-endian raw, Unity Terrain "Import Raw" format)
  Assets/Terrain/terrain_config.json (world size, height scale, import settings for Unity)
  Docs/route_profile.png
  Docs/route_topdown.png
"""
import json
import numpy as np
from PIL import Image

RES = 1025  # Unity terrain heightmap resolution (2^n + 1)
MARGIN = 250.0  # meters of buffer around route bounding box

with open("Assets/Data/route_path.json") as f:
    route = json.load(f)

pts = np.array([[p["x"], p["y"], p["z"]] for p in route["points"]])
xs, ys, zs = pts[:, 0], pts[:, 1], pts[:, 2]

min_x, max_x = xs.min() - MARGIN, xs.max() + MARGIN
min_z, max_z = zs.min() - MARGIN, zs.max() + MARGIN
world_w = max_x - min_x
world_h = max_z - min_z
min_y, max_y = ys.min() - 60.0, ys.max() + 220.0  # extra headroom for peaks above road
height_range = max_y - min_y

print(f"World size: {world_w:.0f} x {world_h:.0f} m, elevation range {min_y:.0f}-{max_y:.0f} m")

# ---------------------------------------------------------------------------
# 1. Base grid + fractal noise (diamond-square-ish via successive upsampled
#    noise octaves -> cheap fBm without extra deps)
# ---------------------------------------------------------------------------
def fbm(res, octaves=5, seed=7):
    rng = np.random.default_rng(seed)
    total = np.zeros((res, res), dtype=np.float64)
    amp = 1.0
    amp_sum = 0.0
    size = 5
    for o in range(octaves):
        layer = rng.random((size, size))
        img = Image.fromarray((layer * 255).astype(np.uint8))
        img = img.resize((res, res), Image.BICUBIC)
        total += amp * (np.asarray(img).astype(np.float64) / 255.0)
        amp_sum += amp
        amp *= 0.5
        size = min(size * 2, res)
    return total / amp_sum

noise = fbm(RES, octaves=6, seed=42)
noise = (noise - noise.mean())  # center around 0

# ---------------------------------------------------------------------------
# 2. Distance-to-route field (for road flattening + ridge shaping)
# ---------------------------------------------------------------------------
grid_x = np.linspace(min_x, max_x, RES)
grid_z = np.linspace(min_z, max_z, RES)
GX, GZ = np.meshgrid(grid_x, grid_z)  # GZ rows = terrain "north" axis

# Sub-sample route for distance queries (perf)
step = max(1, len(pts) // 700)
route_xy = pts[::step, [0, 2]]
route_h = pts[::step, 1]

# For each grid cell find nearest route point (vectorized, chunked over rows)
nearest_dist = np.zeros((RES, RES), dtype=np.float64)
nearest_h = np.zeros((RES, RES), dtype=np.float64)
route_x = route_xy[:, 0]
route_z = route_xy[:, 1]

for row in range(RES):
    dx = GX[row, :][:, None] - route_x[None, :]
    dz = GZ[row, :][:, None] - route_z[None, :]
    d2 = dx * dx + dz * dz
    idx = np.argmin(d2, axis=1)
    nearest_dist[row, :] = np.sqrt(d2[np.arange(RES), idx])
    nearest_h[row, :] = route_h[idx]

# ---------------------------------------------------------------------------
# 3. Compose height field:
#    - Road corridor (<18m) sits at road height (flattened for drivability)
#    - 18-45m shoulder blends road height up into terrain
#    - Beyond that, terrain rises with noise into ridges/cliffs, biased
#      higher further from the road (creates the valley the road runs through)
# ---------------------------------------------------------------------------
road_half_width = 9.0
shoulder = 45.0
ridge_gain = 95.0       # how high ridges rise above the road as distance increases
cliff_sharpness = 1.6   # >1 = steeper cliff falloff (rockier)

t = np.clip((nearest_dist - road_half_width) / (shoulder - road_half_width), 0, 1)
t_far = np.clip((nearest_dist - shoulder) / 260.0, 0, 1) ** (1.0 / cliff_sharpness)

blended = nearest_h.copy()
blended += t * (noise * 18.0)                       # gentle noise on shoulders
blended += t_far * (ridge_gain + noise * 40.0)       # rockier rise further out

height_field = blended

# ---------------------------------------------------------------------------
# 4. Carve river channel around the river_crossing index
# ---------------------------------------------------------------------------
river_idx = route.get("river_crossing_point_index")
if river_idx is not None:
    rx, ry, rz = pts[river_idx]
    dist_from_river_line = np.abs(GX - rx) * 0.0  # placeholder
    # river runs roughly perpendicular to road heading here; approximate as
    # a band along X near the crossing's Z, widened along X
    band = np.exp(-((GZ - rz) ** 2) / (2 * 40.0 ** 2))
    height_field -= band * 14.0  # carve a shallow riverbed

# ---------------------------------------------------------------------------
# 5. Flatten a pad around the village for building placement
# ---------------------------------------------------------------------------
village_idx = route.get("village_start_index")
if village_idx is not None:
    vx, vy, vz = pts[village_idx]
    dist_v = np.sqrt((GX - vx) ** 2 + (GZ - vz) ** 2)
    flatten_w = np.clip(1.0 - dist_v / 120.0, 0, 1) ** 2
    height_field = height_field * (1 - flatten_w) + vy * flatten_w

# Clip and normalize to 0..65535 (16-bit) for Unity RAW/PNG import
height_field = np.clip(height_field, min_y, max_y)
norm = (height_field - min_y) / (max_y - min_y)
norm16 = (norm * 65535.0).astype(np.uint16)

# ---------------------------------------------------------------------------
# 6. Save outputs
# ---------------------------------------------------------------------------
img16 = Image.fromarray(norm16, mode="I;16")
img16.save("Assets/Terrain/heightmap.png")

# Raw little-endian 16-bit, row-major - Unity Terrain "Import Raw" compatible
norm16.astype("<u2").tofile("Assets/Terrain/heightmap.raw")

terrain_config = {
    "heightmap_resolution": RES,
    "raw_format": "16-bit unsigned, little-endian, row-major, top-left origin",
    "unity_terrain_size": {
        "width_m": round(world_w, 1),
        "length_m": round(world_h, 1),
        "height_m": round(max_y - min_y, 1)
    },
    "world_bounds": {
        "min_x": round(min_x, 1), "max_x": round(max_x, 1),
        "min_z": round(min_z, 1), "max_z": round(max_z, 1),
        "min_y": round(min_y, 1), "max_y": round(max_y, 1)
    },
    "terrain_position_offset": {"x": round(min_x, 1), "y": round(min_y, 1), "z": round(min_z, 1)},
    "import_instructions": [
        "Unity: GameObject > 3D Object > Terrain",
        "Set Terrain Width/Length/Height from unity_terrain_size above",
        "Terrain Settings > Import Raw > select heightmap.raw",
        "Byte Order: Windows (little-endian), Width/Height: 1025x1025, Bit Depth: 16 bit",
        "Position the Terrain GameObject at terrain_position_offset",
        "For low-poly mobile perf: set Pixel Error 15-25, Base Map Dist 400-600, disable tree/detail GPU instancing if unsupported on target devices"
    ]
}
with open("Assets/Terrain/terrain_config.json", "w") as f:
    json.dump(terrain_config, f, indent=2)

print("Wrote heightmap.png, heightmap.raw, terrain_config.json")

# ---------------------------------------------------------------------------
# 7. Docs: elevation profile + top-down map (for humans reviewing the project)
# ---------------------------------------------------------------------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

dist = [p["distance_m"] for p in [] ]  # not stored per-point in route.json; recompute
cum = np.zeros(len(pts))
seglens = np.sqrt(np.sum(np.diff(pts[:, [0, 2]], axis=0) ** 2, axis=1))
cum[1:] = np.cumsum(seglens)

with open("Assets/Data/checkpoints.json") as f:
    cps = json.load(f)["checkpoints"]

fig, ax = plt.subplots(figsize=(11, 4))
ax.plot(cum / 1000.0, ys, color="#7a4a2a", linewidth=2)
ax.fill_between(cum / 1000.0, ys, ys.min() - 20, color="#e8d9c3", alpha=0.5)
for cp in cps:
    idx = cp["index"]
    ax.axvline(cum[idx] / 1000.0, color="#c0392b", linestyle="--", linewidth=0.8)
    ax.annotate(cp["id"], (cum[idx] / 1000.0, ys[idx] + 10), fontsize=8, rotation=90, va="bottom")
ax.set_xlabel("Distance (km)")
ax.set_ylabel("Elevation (m)")
ax.set_title("Extreme Mountain Offroad — Elevation Profile (14.0 km)")
fig.tight_layout()
fig.savefig("Docs/route_profile.png", dpi=140)

fig2, ax2 = plt.subplots(figsize=(7, 7))
sc = ax2.scatter(xs, zs, c=ys, cmap="terrain", s=3)
ax2.plot(xs, zs, color="black", linewidth=0.4, alpha=0.4)
for cp in cps:
    p = cp["position"]
    ax2.scatter([p["x"]], [p["z"]], color="red", s=60, zorder=5, marker="^")
    ax2.annotate(cp["id"], (p["x"], p["z"]), fontsize=8, xytext=(4, 4), textcoords="offset points")
ax2.set_aspect("equal")
ax2.set_xlabel("X (m)")
ax2.set_ylabel("Z (m)")
ax2.set_title("Extreme Mountain Offroad — Top-down Route Map")
plt.colorbar(sc, ax=ax2, label="Elevation (m)")
fig2.tight_layout()
fig2.savefig("Docs/route_topdown.png", dpi=140)

print("Wrote Docs/route_profile.png and Docs/route_topdown.png")
