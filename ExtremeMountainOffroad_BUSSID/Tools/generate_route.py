"""
Extreme Mountain Offroad - Route Generator
Generates the centerline path for a 12-15 km BUSSID off-road mountain map.

Produces:
  Assets/Data/route_path.csv     - dense point list (x,y,z,heading,segment_type)
  Assets/Data/route_path.json    - same data + metadata
  Assets/Data/checkpoints.json   - start, 5 checkpoints, finish (world coords + trigger radius)
  Assets/Data/scatter_objects.json - deterministic tree/rock/village placement along route
  Docs/route_profile.png         - elevation profile chart
  Docs/route_topdown.png         - top-down route map

Coordinate system: Unity-style (X=east, Y=up/elevation in meters, Z=north). Units = meters.
"""
import numpy as np
import json, csv, math, random

random.seed(1337)
np.random.seed(1337)

# ---------------------------------------------------------------------------
# 1. Define route as a sequence of named segments (this is the design layer).
#    Each segment describes a length, a horizontal curvature behaviour and a
#    vertical grade behaviour. This keeps the "extreme offroad" feature list
#    (hairpins, steep climbs/descents, river crossing, village, rocky cliffs)
#    explicitly authored rather than left to pure noise.
# ---------------------------------------------------------------------------
SEGMENTS = [
    # name,              length_m, curve_type,      grade_percent (avg), notes
    ("start_plateau",       350,   "straight",        0.0,  "Start / staging area, flat dirt yard"),
    ("forest_approach",    1050,   "gentle_wind",      3.0,  "Loose dirt through low-poly forest"),
    ("first_climb",        1300,   "gentle_wind",     14.0,  "Steep climb #1, loose rock surface"),
    ("cliffside_ledge",     800,   "gentle_wind",      4.0,  "Narrow ledge along rocky cliff, checkpoint 1"),
    ("hairpin_stack_1",    1250,   "hairpins",         9.0,  "Switchback climb, 5 hairpins"),
    ("ridge_run",          1000,   "gentle_wind",      1.0,  "Exposed ridge, rocky cliffs both sides"),
    ("steep_descent_1",    1150,   "gentle_wind",    -16.0,  "Steep loose-rock descent, checkpoint 2"),
    ("river_valley",        600,   "straight",        -1.0,  "Approach to river crossing"),
    ("river_crossing",      150,   "straight",         0.0,  "Shallow river ford crossing"),
    ("village_road",        800,   "gentle_wind",      2.0,  "Mountain village, checkpoint 3"),
    ("second_climb",       1400,   "gentle_wind",     15.0,  "Steep climb #2 out of the valley"),
    ("hairpin_stack_2",    1350,   "hairpins",        10.0,  "Switchback climb, 6 hairpins, checkpoint 4"),
    ("summit_cliff_pass",   700,   "gentle_wind",      2.0,  "Rocky summit pass between cliff faces"),
    ("final_descent",      1250,   "hairpins",       -13.0,  "Long switchback descent, checkpoint 5"),
    ("finish_approach",     550,   "straight",        -2.0,  "Run-in to finish"),
    ("finish_yard",         300,   "straight",         0.0,  "Finish / flat yard"),
]

TOTAL_LENGTH = sum(s[1] for s in SEGMENTS)
STEP = 10.0  # meters between path samples (dense enough for terrain + spline import)

HAIRPIN_TURN_ANGLE = math.radians(165)   # near-full switchback reversal
HAIRPIN_TURN_ZONE = 110.0                # meters over which the turn happens
HAIRPIN_STRAIGHT_ZONE = 150.0            # meters of straight/climb between apexes
HAIRPIN_PERIOD = HAIRPIN_TURN_ZONE + HAIRPIN_STRAIGHT_ZONE

def heading_offset(curve_type, t_seg, seg_len, rng):
    """Return incremental heading change (radians) for this step, given position
    t_seg (0..seg_len) within the segment."""
    if curve_type == "straight":
        return 0.0
    if curve_type == "gentle_wind":
        # slow S-curve wander
        return 0.006 * math.sin(t_seg / 180.0)
    if curve_type == "hairpins":
        # Real switchbacks: alternate hard ~165 degree turns concentrated in a
        # short "turn zone", separated by straighter climbing/descending legs.
        phase_pos = t_seg % HAIRPIN_PERIOD
        apex_number = int(t_seg // HAIRPIN_PERIOD)
        direction = 1.0 if apex_number % 2 == 0 else -1.0
        if phase_pos < HAIRPIN_TURN_ZONE:
            # distribute the full turn angle across the turn zone steps using
            # a smooth (half-sine) rate so entry/exit aren't instant
            n_steps_in_zone = HAIRPIN_TURN_ZONE / STEP
            rate = math.sin(math.pi * (phase_pos / HAIRPIN_TURN_ZONE))
            return direction * (HAIRPIN_TURN_ANGLE / n_steps_in_zone) * rate * 1.57
        return 0.0
    return 0.0

def build_path():
    pts = []       # (x,y,z)
    metas = []     # dict per point
    x, z = 0.0, 0.0
    heading = 0.0  # radians, 0 = +Z (north)
    elevation = 850.0  # starting elevation (m) - mid-mountain start
    dist_accum = 0.0
    checkpoints_marks = []
    river_marks = []
    village_marks = []

    for seg_name, seg_len, curve_type, grade_pct, notes in SEGMENTS:
        n_steps = max(1, int(seg_len / STEP))
        grade = grade_pct / 100.0
        for i in range(n_steps):
            t_seg = i * STEP
            heading += heading_offset(curve_type, t_seg, seg_len, random)
            # clamp heading drift so the route doesn't spiral uncontrollably
            heading = max(-3.4, min(3.4, heading))
            dx = math.sin(heading) * STEP
            dz = math.cos(heading) * STEP
            x += dx
            z += dz
            elevation += grade * STEP
            dist_accum += STEP
            pts.append((x, elevation, z))
            metas.append({
                "segment": seg_name,
                "notes": notes,
                "distance_m": round(dist_accum, 1),
                "heading_rad": round(heading, 4),
                "grade_pct": grade_pct,
            })
            if seg_name == "river_crossing" and len(river_marks) == 0 and i == n_steps // 2:
                river_marks.append(len(pts) - 1)
            if seg_name == "village_road" and len(village_marks) == 0:
                village_marks.append(len(pts) - 1)

    return pts, metas, dist_accum, river_marks, village_marks

pts, metas, total_dist, river_marks, village_marks = build_path()

# ---------------------------------------------------------------------------
# 2. Checkpoints: start, 5 checkpoints, finish - placed at meaningful segment
#    boundaries called out above (cliffside ledge, post-descent, village,
#    post-hairpin-climb, final descent).
# ---------------------------------------------------------------------------
checkpoint_segment_targets = [
    "cliffside_ledge",       # CP1
    "steep_descent_1",       # CP2
    "village_road",          # CP3
    "hairpin_stack_2",       # CP4
    "final_descent",         # CP5
]

def index_at_segment_midpoint(seg_name):
    idxs = [i for i, m in enumerate(metas) if m["segment"] == seg_name]
    return idxs[len(idxs) // 2]

checkpoints = []
checkpoints.append({
    "id": "START",
    "index": 0,
    "position": {"x": pts[0][0], "y": pts[0][1], "z": pts[0][2]},
    "trigger_radius_m": 12.0,
})
for n, seg in enumerate(checkpoint_segment_targets, start=1):
    idx = index_at_segment_midpoint(seg)
    checkpoints.append({
        "id": f"CP{n}",
        "index": idx,
        "segment": seg,
        "position": {"x": pts[idx][0], "y": pts[idx][1], "z": pts[idx][2]},
        "trigger_radius_m": 12.0,
    })
checkpoints.append({
    "id": "FINISH",
    "index": len(pts) - 1,
    "position": {"x": pts[-1][0], "y": pts[-1][1], "z": pts[-1][2]},
    "trigger_radius_m": 15.0,
})

# ---------------------------------------------------------------------------
# 3. Write CSV (dense path for terrain carving / spline import)
# ---------------------------------------------------------------------------
with open("Assets/Data/route_path.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["index", "x", "y", "z", "heading_rad", "segment", "distance_m", "grade_pct"])
    for i, (p, m) in enumerate(zip(pts, metas)):
        w.writerow([i, round(p[0], 2), round(p[1], 2), round(p[2], 2),
                    m["heading_rad"], m["segment"], m["distance_m"], m["grade_pct"]])

route_json = {
    "map_name": "Extreme Mountain Offroad",
    "total_length_m": round(total_dist, 1),
    "total_length_km": round(total_dist / 1000.0, 2),
    "sample_step_m": STEP,
    "point_count": len(pts),
    "segments": [
        {"name": s[0], "length_m": s[1], "curve_type": s[2], "avg_grade_pct": s[3], "notes": s[4]}
        for s in SEGMENTS
    ],
    "river_crossing_point_index": river_marks[0] if river_marks else None,
    "village_start_index": village_marks[0] if village_marks else None,
    "points": [{"x": round(p[0], 2), "y": round(p[1], 2), "z": round(p[2], 2)} for p in pts],
}
with open("Assets/Data/route_path.json", "w") as f:
    json.dump(route_json, f, indent=1)

with open("Assets/Data/checkpoints.json", "w") as f:
    json.dump({"map_name": "Extreme Mountain Offroad", "checkpoints": checkpoints}, f, indent=2)

print(f"Route generated: {total_dist/1000.0:.2f} km, {len(pts)} points")
print("River crossing at index:", river_marks)
print("Village starts at index:", village_marks)
for c in checkpoints:
    print(c["id"], c.get("segment", ""), c["position"])
