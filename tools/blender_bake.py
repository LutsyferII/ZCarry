# Blender-side step of ZCarry ground model pipeline (run headless by tools/build_models.py).
#
# The image-to-3D models only carry per-vertex colors (COLOR_0 / DAE COLOR input), no
# image textures and no UVs. This script:
#   1. imports the delivered model (.dae preferred, .glb fallback),
#   2. joins meshes, applies transforms and moves the mesh so its origin is bottom-center
#      (X/Y centered, min Z = 0) - the AI exports are centered on the origin,
#   2b. welds coincident vertices (AI exports duplicate every vertex per triangle
#      corner: verts ~= 3 * tris; unwelded topology gives each triangle its own UV
#      island and flat facets in the baked texture) and shades smooth,
#   3. unwraps with Smart UV Project (89 deg, packed islands with a small margin),
#   4. bakes the vertex Color attribute through an Emission shader into <out>.png (base color),
#   5. strips the color attributes (after baking) and exports Collada (.dae) with UVs only
#      for LSLib -> GR2 conversion, so the GR2 matches vanilla static meshes
#      (color=0 colors=None).
#
# Usage:
#   blender.exe -b -P tools/blender_bake.py -- <in.dae|in.glb> <out_bm.png> <out.dae> [size] [margin_px] [world_height]
# Optional world_height (largest dimension in world units / metres) bakes the
# scale into the exported mesh geometry; default 1.0 keeps the old normalized
# 1-unit mesh (packs rely on RT Scale; drops must carry their real gem size in
# the mesh because RT Scale proved unreliable for dropped items).
import bpy
import os
import sys
import time
from math import radians
from mathutils import Matrix

args = sys.argv[sys.argv.index("--") + 1:]
src, out_png, out_dae = args[0], args[1], args[2]
size = int(args[3]) if len(args) > 3 else 1024
margin_px = int(args[4]) if len(args) > 4 else 16
world_height = float(args[5]) if len(args) > 5 else 1.0

t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
if ext == ".dae":
    bpy.ops.wm.collada_import(filepath=src)
else:
    bpy.ops.import_scene.gltf(filepath=src)

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    raise SystemExit("no mesh objects in " + src)

for o in bpy.context.scene.objects:
    o.select_set(False)
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.name = "ZCarryMesh"

# Apply object transforms, then re-origin to bottom-center.
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# Vertex colors are optional: pack models carry per-corner colors we bake into BM;
# the shared droplet (Drop.dae) has none and gets flat tinted textures from build_models.

# Weld coincident vertices (unwelded AI exports have one vertex per triangle
# corner: no shared edges -> per-triangle UV islands and flat shaded facets).
# Then mark non-manifold edges and creases > 60 deg as sharp: AI meshes contain
# overlapping / non-manifold faces whose averaged vertex normals cancel out
# (those triangles render black in Blender / bright white glints in BG3).
# Splitting normals along those edges keeps smooth shading on real surfaces.
import bmesh
v_before = len(obj.data.vertices)
bm = bmesh.new()
bm.from_mesh(obj.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
# Drop loose edges/verts: some delivered DAEs carry stray <lines> elements that
# Blender imports as wire edges and LSLib then rejects ("Lines found in input").
loose_e = [e for e in bm.edges if not e.link_faces]
if loose_e:
    bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
loose_v = [v for v in bm.verts if not v.link_edges]
if loose_v:
    bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
n_sharp = 0
for e in bm.edges:
    if len(e.link_faces) != 2 or e.calc_face_angle(0.0) > radians(60.0):
        e.smooth = False
        n_sharp += 1
bm.to_mesh(obj.data)
bm.free()
obj.data.update()
v_after = len(obj.data.vertices)
if obj.data.has_custom_normals:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
for p in obj.data.polygons:
    p.use_smooth = True
obj.data.update()
print("WELD", os.path.basename(src), "verts %d -> %d sharp_edges %d loose_edges %d loose_verts %d" % (
    v_before, v_after, n_sharp, len(loose_e), len(loose_v)))
xs = [v.co.x for v in obj.data.vertices]
ys = [v.co.y for v in obj.data.vertices]
zs = [v.co.z for v in obj.data.vertices]
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
cx = (max(xs) + min(xs)) * 0.5
cy = (max(ys) + min(ys)) * 0.5
cz = min(zs)
obj.data.transform(Matrix.Translation((-cx, -cy, -cz)))
obj.data.update()
# Normalize the mesh so its largest axis equals world_height (1 unit by
# default; AI exports arrive in arbitrary units: some are ~1 unit, some 5-12).
# Every pack shares the same 1-unit mesh + RT Scale; essence drops pass their
# real world height (DROP_MESH_HEIGHT) so the scale is baked into the GR2.
ndims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
scale_norm = world_height / max(ndims)
obj.data.transform(Matrix.Scale(scale_norm, 4))
obj.data.update()

# UV unwrap.
if obj.data.uv_layers:
    while obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers[0])
obj.data.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=radians(89.0), island_margin=0.004,
                         area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")

if obj.data.color_attributes:
    ca = obj.data.color_attributes.active_color or obj.data.color_attributes[0]
    print("BAKE_SRC", os.path.basename(src), "tris", tris, "verts", len(obj.data.vertices),
          "dims", tuple(round(d, 3) for d in dims), "norm_scale %.4f" % scale_norm,
          "color", ca.name, ca.domain, ca.data_type)

    # Emission bake of the vertex color into the UV-mapped image.
    mat = bpy.data.materials.new("ZCarryBake")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (0, 0)
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.location = (-250, 0)
    attr.layer_name = ca.name
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-250, -300)
    img = bpy.data.images.new("ZCarryBakeImg", size, size, alpha=False)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    nt.links.new(attr.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    nt.nodes.active = tex
    obj.data.materials.clear()
    obj.data.materials.append(mat)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    bpy.ops.object.bake(type="EMIT", margin=margin_px, margin_type="EXTEND", use_clear=True)
    img.filepath_raw = out_png
    img.file_format = "PNG"
    img.save()
    print("BAKE_OUT", out_png, os.path.getsize(out_png))

    # The vertex colors are only a baking source: after the EMIT bake they live in the
    # BM texture. Strip them before exporting so LSLib writes the same vertex layout as
    # vanilla static ground meshes (color=0 colors=None).
    for _ in range(len(obj.data.color_attributes)):
        obj.data.color_attributes.remove(obj.data.color_attributes[0])
else:
    print("BAKE_SRC", os.path.basename(src), "tris", tris, "verts", len(obj.data.vertices),
          "dims", tuple(round(d, 3) for d in dims), "norm_scale %.4f" % scale_norm,
          "color none (flat tint from build_models)")

# Export DAE (with UVs) for LSLib -> GR2.
for o in bpy.context.scene.objects:
    o.select_set(o == obj)
bpy.ops.wm.collada_export(filepath=out_dae, selected=True, apply_modifiers=True)
print("BAKE_DAE", out_dae, os.path.getsize(out_dae), "in %.1fs" % (time.time() - t0))
