"""
Extreme Mountain Offroad - Low-poly Mesh Generator (mobile-optimized)

Generates plain-text Wavefront OBJ meshes for all scenery/gameplay props.
All meshes are deliberately low-poly (few hundred tris max) and use simple
convex/near-convex shapes so Unity's Mesh Collider (or simpler primitive
colliders) stay cheap on Android.

Output: Assets/Meshes/*.obj  (+ matching .mtl with flat vertex-color-ish
simple materials referenced by name only; actual PBR textures are NOT
included - see README "Remaining Build Step" for texturing in Unity).
"""
import math, os

OUT = "Assets/Meshes"
os.makedirs(OUT, exist_ok=True)

def write_obj(name, verts, faces, mtl_name="default"):
    path = os.path.join(OUT, f"{name}.obj")
    with open(path, "w") as f:
        f.write(f"# {name}.obj - low-poly, generated procedurally\n")
        f.write(f"mtllib {name}.mtl\nusemtl {mtl_name}\n")
        for v in verts:
            f.write(f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
        for face in faces:
            f.write("f " + " ".join(str(i + 1) for i in face) + "\n")
    with open(os.path.join(OUT, f"{name}.mtl"), "w") as f:
        f.write(f"newmtl {mtl_name}\nKd 0.6 0.6 0.6\nKa 0.1 0.1 0.1\nKs 0.0 0.0 0.0\n")
    tri_count = sum(len(f_) - 2 for f_ in faces)
    print(f"{name}: {len(verts)} verts, {len(faces)} faces (~{tri_count} tris)")

def ring(cx, cy, cz, radius, sides, y_off=0):
    pts = []
    for i in range(sides):
        a = 2 * math.pi * i / sides
        pts.append((cx + radius * math.cos(a), cy + y_off, cz + radius * math.sin(a)))
    return pts

# ---------------------------------------------------------------------------
# TREE (low-poly pine): 1 trunk cylinder (6 sides) + 3 stacked cone tiers
# ~60 tris
# ---------------------------------------------------------------------------
def make_tree():
    verts = []
    faces = []
    sides = 6
    trunk_r, trunk_h = 0.18, 1.2
    base = ring(0, 0, 0, trunk_r, sides)
    top = ring(0, trunk_h, 0, trunk_r, sides)
    verts += base + top
    n = sides
    for i in range(sides):
        a, b = i, (i + 1) % sides
        faces.append([a, b, n + b, n + a])
    # trunk bottom cap
    faces.append(list(range(sides))[::-1])

    tier_specs = [(1.1, 1.6, trunk_h - 0.1), (0.85, 1.5, trunk_h + 1.1), (0.55, 1.3, trunk_h + 2.2)]
    for radius, height, y_base in tier_specs:
        base_idx = len(verts)
        base_ring = ring(0, y_base, 0, radius, sides)
        apex = (0, y_base + height, 0)
        verts += base_ring
        apex_idx = len(verts)
        verts.append(apex)
        for i in range(sides):
            a, b = base_idx + i, base_idx + (i + 1) % sides
            faces.append([a, b, apex_idx])
        faces.append(list(range(base_idx, base_idx + sides))[::-1])
    return verts, faces

write_obj("tree_pine_lowpoly", *make_tree())

# ---------------------------------------------------------------------------
# ROCK (two variants): irregular low-poly boulder from a jittered icosahedron-
# like point set (simple octahedron subdivided once, jittered) ~ 40-80 tris
# ---------------------------------------------------------------------------
def make_rock(seed, scale=1.0, squash=1.0):
    import random
    rng = random.Random(seed)
    # octahedron base
    base_verts = [
        (0, 1, 0), (0, -1, 0),
        (1, 0, 0), (-1, 0, 0),
        (0, 0, 1), (0, 0, -1),
    ]
    base_faces = [
        [0, 2, 4], [0, 4, 3], [0, 3, 5], [0, 5, 2],
        [1, 4, 2], [1, 3, 4], [1, 5, 3], [1, 2, 5],
    ]
    # subdivide once for more silhouette detail
    verts = list(base_verts)
    faces = []
    midpoint_cache = {}
    def midpoint(i, j):
        key = tuple(sorted((i, j)))
        if key in midpoint_cache:
            return midpoint_cache[key]
        vi, vj = verts[i], verts[j]
        m = tuple((vi[k] + vj[k]) / 2 for k in range(3))
        verts.append(m)
        idx = len(verts) - 1
        midpoint_cache[key] = idx
        return idx
    for tri in base_faces:
        a, b, c = tri
        ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
        faces += [[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]]
    # normalize to sphere then jitter radially for rock irregularity
    jittered = []
    for v in verts:
        length = math.sqrt(sum(c * c for c in v)) or 1.0
        nv = tuple(c / length for c in v)
        jitter = 1.0 + rng.uniform(-0.28, 0.28)
        jittered.append((nv[0] * jitter * scale, nv[1] * jitter * scale * squash, nv[2] * jitter * scale))
    return jittered, faces

write_obj("rock_boulder_lowpoly_A", *make_rock(11, scale=0.9, squash=0.8))
write_obj("rock_boulder_lowpoly_B", *make_rock(29, scale=1.4, squash=0.55))

# ---------------------------------------------------------------------------
# CLIFF CHUNK (large angular rock face piece for lining cliffside/ledge road)
# Extruded jagged silhouette, ~10m tall wall segment. ~90 tris
# ---------------------------------------------------------------------------
def make_cliff_chunk():
    import random
    rng = random.Random(5)
    width, depth, height = 12.0, 6.0, 10.0
    n_top = 8
    top_pts = []
    for i in range(n_top + 1):
        x = -width / 2 + width * i / n_top
        z = rng.uniform(-depth / 2, depth / 2) * 0.5
        y = height + rng.uniform(-1.5, 2.5)
        top_pts.append((x, y, z))
    bottom_pts = [(-width / 2, 0, 0), (width / 2, 0, 0)]
    verts = []
    faces = []
    # front jagged face wall: for each segment between top points, drop to a
    # shared base line (simple to keep tri count low + collider-friendly)
    base_l = (-width / 2, 0, -0.2)
    base_r = (width / 2, 0, -0.2)
    verts.append(base_l)  # 0
    verts.append(base_r)  # 1
    top_start_idx = len(verts)
    verts += top_pts
    for i in range(n_top):
        a = top_start_idx + i
        b = top_start_idx + i + 1
        # quad down to base line, using proportional base positions
        t0 = i / n_top
        t1 = (i + 1) / n_top
        base0 = (base_l[0] + (base_r[0] - base_l[0]) * t0, 0, -0.2)
        base1 = (base_l[0] + (base_r[0] - base_l[0]) * t1, 0, -0.2)
        bi0 = len(verts); verts.append(base0)
        bi1 = len(verts); verts.append(base1)
        faces.append([bi0, bi1, b, a])
    # back face (simple flat backing so it reads as solid from behind, cheap)
    back_offset = -depth
    back_start = len(verts)
    for (x, y, z) in top_pts:
        verts.append((x, y, z + back_offset))
    for i in range(n_top):
        a, b = back_start + i, back_start + i + 1
        faces.append([b, a, top_start_idx + i, top_start_idx + i + 1])
    return verts, faces

write_obj("cliff_chunk_lowpoly", *make_cliff_chunk())

# ---------------------------------------------------------------------------
# VILLAGE HUT (simple box body + pyramid roof) ~24 tris
# ---------------------------------------------------------------------------
def make_hut(w=4.0, d=3.5, wall_h=2.4, roof_h=1.8):
    verts = [
        (-w/2, 0, -d/2), (w/2, 0, -d/2), (w/2, 0, d/2), (-w/2, 0, d/2),
        (-w/2, wall_h, -d/2), (w/2, wall_h, -d/2), (w/2, wall_h, d/2), (-w/2, wall_h, d/2),
    ]
    faces = [
        [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],  # walls
        [0, 3, 2, 1],  # floor
    ]
    # roof (pyramid, overhanging slightly)
    ov = 0.35
    roof_base = [
        (-w/2 - ov, wall_h, -d/2 - ov), (w/2 + ov, wall_h, -d/2 - ov),
        (w/2 + ov, wall_h, d/2 + ov), (-w/2 - ov, wall_h, d/2 + ov),
    ]
    base_idx = len(verts)
    verts += roof_base
    apex_idx = len(verts)
    verts.append((0, wall_h + roof_h, 0))
    for i in range(4):
        a, b = base_idx + i, base_idx + (i + 1) % 4
        faces.append([a, b, apex_idx])
    return verts, faces

write_obj("village_hut_lowpoly", *make_hut())

# small variant for visual variety
write_obj("village_hut_lowpoly_small", *make_hut(w=3.0, d=2.6, wall_h=2.0, roof_h=1.4))

# ---------------------------------------------------------------------------
# WOODEN BRIDGE (river crossing support / rails - flat drivable deck already
# comes from the terrain ford; this is the decorative rail + support version
# for a raised plank bridge option) ~48 tris
# ---------------------------------------------------------------------------
def make_bridge(length=14.0, width=4.5, deck_h=0.3, rail_h=0.9):
    verts = [
        (-width/2, 0, -length/2), (width/2, 0, -length/2),
        (width/2, 0, length/2), (-width/2, 0, length/2),
        (-width/2, deck_h, -length/2), (width/2, deck_h, -length/2),
        (width/2, deck_h, length/2), (-width/2, deck_h, length/2),
    ]
    faces = [
        [4, 5, 6, 7],               # deck top
        [0, 1, 5, 4], [2, 3, 7, 6], # end caps
    ]
    # rails as thin boxes along both edges
    def add_rail(x_edge):
        base = len(verts)
        rverts = [
            (x_edge - 0.08, deck_h, -length/2), (x_edge + 0.08, deck_h, -length/2),
            (x_edge + 0.08, deck_h, length/2), (x_edge - 0.08, deck_h, length/2),
            (x_edge - 0.08, deck_h + rail_h, -length/2), (x_edge + 0.08, deck_h + rail_h, -length/2),
            (x_edge + 0.08, deck_h + rail_h, length/2), (x_edge - 0.08, deck_h + rail_h, length/2),
        ]
        verts.extend(rverts)
        faces.append([base+4, base+5, base+6, base+7])
        faces.append([base+0, base+1, base+5, base+4])
        faces.append([base+2, base+3, base+7, base+6])
    add_rail(-width/2)
    add_rail(width/2)
    return verts, faces

write_obj("bridge_wood_lowpoly", *make_bridge())

# ---------------------------------------------------------------------------
# CHECKPOINT ARCH (visual marker for CP1-CP5 / start / finish gates) ~40 tris
# ---------------------------------------------------------------------------
def make_checkpoint_arch(span=8.0, post_h=4.5, post_r=0.25, sides=6, beam_h=0.5):
    verts = []
    faces = []
    def add_post(cx, cz):
        base = len(verts)
        b = ring(cx, 0, cz, post_r, sides)
        t = ring(cx, post_h, cz, post_r, sides)
        verts.extend(b + t)
        for i in range(sides):
            a1, b1 = base + i, base + (i + 1) % sides
            faces.append([a1, b1, base + sides + (i + 1) % sides, base + sides + i])
    add_post(-span/2, 0)
    add_post(span/2, 0)
    # top beam (simple box)
    base = len(verts)
    bh = beam_h
    bverts = [
        (-span/2 - post_r, post_h, -post_r), (span/2 + post_r, post_h, -post_r),
        (span/2 + post_r, post_h, post_r), (-span/2 - post_r, post_h, post_r),
        (-span/2 - post_r, post_h + bh, -post_r), (span/2 + post_r, post_h + bh, -post_r),
        (span/2 + post_r, post_h + bh, post_r), (-span/2 - post_r, post_h + bh, post_r),
    ]
    verts.extend(bverts)
    faces.append([base+0, base+1, base+5, base+4])
    faces.append([base+1, base+2, base+6, base+5])
    faces.append([base+2, base+3, base+7, base+6])
    faces.append([base+3, base+0, base+4, base+7])
    faces.append([base+4, base+5, base+6, base+7])
    return verts, faces

write_obj("checkpoint_arch_lowpoly", *make_checkpoint_arch())

print("\nAll low-poly meshes generated in Assets/Meshes/")
