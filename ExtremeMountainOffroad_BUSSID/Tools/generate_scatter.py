"""
Extreme Mountain Offroad - Scatter / Prop Placement Generator

Reads the route path + checkpoints and deterministically places:
 - Trees (forest_approach, ridge areas, village outskirts)
 - Rocks/boulders (everywhere, denser on cliffside/ridge/hairpin segments)
 - Cliff chunks (cliffside_ledge, ridge_run, summit_cliff_pass - lining one
   or both sides of the road)
 - Village huts (clustered around the village_road segment)
 - A wooden bridge prop at the river crossing
 - Checkpoint arches at START, CP1-5, FINISH (position + rotation matching
   road heading so BUSSID/Unity can drop the prefab directly)

Output: Assets/Data/scatter_objects.json
    Each entry: {prefab, position:{x,y,z}, rotation_y_deg, scale, collider}

"collider" tells Unity/BUSSID importer which physics collider to use, kept
deliberately cheap for Android performance:
  "capsule"  - trees (capsule collider, cheapest for tall thin objects)
  "box"      - huts, bridge, checkpoint arches
  "sphere"   - small rocks
  "mesh_simple" - cliff chunks only (low-poly, static, needed for accurate
                  blocking geometry on a cliff face)
"""
import json, math, random

random.seed(2024)

with open("Assets/Data/route_path.json") as f:
    route = json.load(f)
with open("Assets/Data/checkpoints.json") as f:
    checkpoints = json.load(f)["checkpoints"]

points = route["points"]
segments_by_index = []
# Rebuild per-index segment name by walking segment lengths (mirrors generate_route.py)
cum = 0
seg_ranges = []
step = route["sample_step_m"]
for seg in route["segments"]:
    n_steps = max(1, int(seg["length_m"] / step))
    seg_ranges.append((cum, cum + n_steps, seg["name"]))
    cum += n_steps

def segment_at(idx):
    for lo, hi, name in seg_ranges:
        if lo <= idx < hi:
            return name
    return seg_ranges[-1][2]

def heading_at(idx):
    # approximate heading using neighboring points
    i0 = max(0, idx - 1)
    i1 = min(len(points) - 1, idx + 1)
    dx = points[i1]["x"] - points[i0]["x"]
    dz = points[i1]["z"] - points[i0]["z"]
    return math.degrees(math.atan2(dx, dz))

scatter = []

def side_offset(idx, distance, side):
    """Return a world position offset to the left(-1)/right(+1) of the road
    at index idx by `distance` meters, using the local road-perpendicular."""
    p = points[idx]
    h = math.radians(heading_at(idx))
    perp_x = math.cos(h) * side
    perp_z = -math.sin(h) * side
    return {
        "x": round(p["x"] + perp_x * distance, 2),
        "y": p["y"],
        "z": round(p["z"] + perp_z * distance, 2),
    }

DENSE_TREE_SEGMENTS = {"forest_approach", "start_plateau", "ridge_run"}
CLIFF_SEGMENTS = {"cliffside_ledge", "ridge_run", "summit_cliff_pass", "hairpin_stack_1", "hairpin_stack_2"}
VILLAGE_SEGMENT = "village_road"
RIVER_SEGMENT = "river_crossing"

tree_prefabs = ["tree_pine_lowpoly"]
rock_prefabs = ["rock_boulder_lowpoly_A", "rock_boulder_lowpoly_B"]

for idx in range(0, len(points), 3):  # every 3rd sample (~30m) for scenery density
    seg = segment_at(idx)
    p = points[idx]

    # --- Trees: both sides, denser in forest/ridge segments ---
    tree_chance = 0.85 if seg in DENSE_TREE_SEGMENTS else 0.30
    if seg not in (RIVER_SEGMENT, VILLAGE_SEGMENT) and random.random() < tree_chance:
        for side in (-1, 1):
            if random.random() < 0.7:
                dist = random.uniform(14, 55)
                pos = side_offset(idx, dist, side)
                pos["y"] += random.uniform(-1.5, 3.0)  # settle into nearby terrain variance
                scatter.append({
                    "prefab": random.choice(tree_prefabs),
                    "position": pos,
                    "rotation_y_deg": round(random.uniform(0, 360), 1),
                    "scale": round(random.uniform(0.8, 1.4), 2),
                    "collider": "capsule",
                    "category": "tree",
                    "segment": seg,
                })

    # --- Rocks: scattered everywhere, denser on cliff/hairpin segments ---
    rock_chance = 0.5 if seg in CLIFF_SEGMENTS else 0.2
    if random.random() < rock_chance:
        side = random.choice([-1, 1])
        dist = random.uniform(10, 40)
        pos = side_offset(idx, dist, side)
        scatter.append({
            "prefab": random.choice(rock_prefabs),
            "position": pos,
            "rotation_y_deg": round(random.uniform(0, 360), 1),
            "scale": round(random.uniform(0.6, 2.2), 2),
            "collider": "sphere",
            "category": "rock",
            "segment": seg,
        })

    # --- Cliff chunks: line the outer edge on cliffside/ridge/hairpin segments ---
    if seg in CLIFF_SEGMENTS and idx % 9 == 0:
        side = -1  # consistently line the "mountain" side
        dist = random.uniform(20, 28)
        pos = side_offset(idx, dist, side)
        scatter.append({
            "prefab": "cliff_chunk_lowpoly",
            "position": pos,
            "rotation_y_deg": round(heading_at(idx) + random.uniform(-10, 10), 1),
            "scale": round(random.uniform(0.9, 1.6), 2),
            "collider": "mesh_simple",
            "category": "cliff",
            "segment": seg,
        })

# --- Village huts: cluster around village_road segment ---
village_indices = [i for i in range(len(points)) if segment_at(i) == VILLAGE_SEGMENT]
if village_indices:
    hut_prefabs = ["village_hut_lowpoly", "village_hut_lowpoly_small"]
    for n, idx in enumerate(village_indices[::12]):
        side = -1 if n % 2 == 0 else 1
        dist = random.uniform(16, 30)
        pos = side_offset(idx, dist, side)
        scatter.append({
            "prefab": random.choice(hut_prefabs),
            "position": pos,
            "rotation_y_deg": round(heading_at(idx) + random.choice([90, -90]), 1),
            "scale": round(random.uniform(0.95, 1.15), 2),
            "collider": "box",
            "category": "village_building",
            "segment": VILLAGE_SEGMENT,
        })

# --- Bridge prop at river crossing ---
river_idx = route.get("river_crossing_point_index")
if river_idx is not None:
    p = points[river_idx]
    scatter.append({
        "prefab": "bridge_wood_lowpoly",
        "position": {"x": p["x"], "y": p["y"] - 0.2, "z": p["z"]},
        "rotation_y_deg": round(heading_at(river_idx), 1),
        "scale": 1.0,
        "collider": "box",
        "category": "bridge",
        "segment": RIVER_SEGMENT,
        "note": "Optional raised bridge. Default route drives through the shallow ford; "
                "place this prop only if you want a drivable plank bridge instead - "
                "align its deck height with the terrain ford depth.",
    })

# --- Checkpoint arches at START / CP1-5 / FINISH ---
for cp in checkpoints:
    idx = cp["index"]
    scatter.append({
        "prefab": "checkpoint_arch_lowpoly",
        "position": cp["position"],
        "rotation_y_deg": round(heading_at(idx), 1),
        "scale": 1.0,
        "collider": "box",
        "category": "checkpoint_marker",
        "checkpoint_id": cp["id"],
    })

with open("Assets/Data/scatter_objects.json", "w") as f:
    json.dump({"map_name": "Extreme Mountain Offroad", "object_count": len(scatter), "objects": scatter}, f, indent=1)

from collections import Counter
cat_counts = Counter(o["category"] for o in scatter)
print(f"Total scatter objects: {len(scatter)}")
for cat, n in cat_counts.items():
    print(f"  {cat}: {n}")
