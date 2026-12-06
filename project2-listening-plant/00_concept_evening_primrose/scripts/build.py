import bpy, bmesh, math, sys
from mathutils import Vector, Euler
OUT = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='CENTIMETERS'; sc.unit_settings.scale_length=0.01

def leaf_mesh(name, length, width, fold):
    # diamond leaf with a centre vein (like the tutorial): base, left, mid, right, tip
    me = bpy.data.meshes.new(name)
    v = [(0,0,0),(-width/2,length*0.45,0),(0,length*0.45,fold),(width/2,length*0.45,0),(0,length,0)]
    f = [(0,1,2),(0,2,3),(1,4,2),(2,4,3)]
    me.from_pydata(v,[],f); me.update()
    return me

col = bpy.context.collection
H = 34.0
stem_me = bpy.data.meshes.new("Stem")
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.5, radius2=0.35, depth=H)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0,0,H/2)); bm.to_mesh(stem_me); bm.free()
stem = bpy.data.objects.new("Stem", stem_me); col.objects.link(stem)

leaves=[]
N=7
for i in range(N):
    t=i/(N-1)
    L = 13 - 5*t; W = L*0.45; fold = 0.9
    ob = bpy.data.objects.new(f"Leaf_{i+1:02d}", leaf_mesh(f"Leaf_{i+1:02d}", L, W, fold)); col.objects.link(ob)
    z = 6 + 25*t
    # spiral, but keep leaves mostly facing the front (-Y): spread between -70 and +70 degrees around front
    ang = [-60,40,-20,65,-45,35,-25][i]
    ob.location=(0,0,z)
    ob.rotation_euler = Euler((math.radians(50 - 15*t), 0, math.radians(180+ang)), 'XYZ')
    leaves.append(ob)

# base plate
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=7, depth=1.2, location=(0,0,0.6)); base=bpy.context.object; base.name="Base"

bpy.ops.wm.save_as_mainfile(filepath=OUT+"/paper_plant.blend")
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=OUT+"/paper_plant.fbx", use_selection=True, apply_unit_scale=True)
bpy.ops.wm.obj_export(filepath=OUT+"/paper_plant.obj", export_selected_objects=True, export_materials=False)

# ---------- preview renders ----------
def mat(name, col, emit=0.0, ecol=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*col,1); p.inputs["Roughness"].default_value=0.9
    if emit: p.inputs["Emission Color"].default_value=(*(ecol or col),1); p.inputs["Emission Strength"].default_value=emit
    return m
paper = mat("Paper",(0.86,0.85,0.82))
for o in [stem,base]+leaves: o.data.materials.append(paper)
w = bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.02,0.02,0.025,1)
cam_d = bpy.data.cameras.new("Cam"); cam=bpy.data.objects.new("Cam",cam_d); col.objects.link(cam)
cam.location=(0,-62,24); cam.rotation_euler=Euler((math.radians(84),0,0)); cam_d.lens=40; sc.camera=cam
ld=bpy.data.lights.new("Key","SPOT"); ld.energy=60000; ld.spot_size=math.radians(50); key=bpy.data.objects.new("Key",ld); col.objects.link(key)
key.location=(0,-60,22); key.rotation_euler=Euler((math.radians(88),0,0))
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.device='CPU'
sc.render.resolution_x=1000; sc.render.resolution_y=1250
sc.view_settings.view_transform='Standard'

def render(fn):
    sc.render.filepath=OUT+"/"+fn; bpy.ops.render.render(write_still=True)
render("preview_1_white_paper.png")
# glowing (healthy) – each leaf slightly different green, like projected light
greens=[(0.10,0.75,0.20),(0.20,0.85,0.12),(0.05,0.65,0.30),(0.30,0.90,0.10),(0.12,0.70,0.25),(0.18,0.85,0.30),(0.25,0.80,0.12)]
ld.energy=45000
for i,o in enumerate(leaves):
    o.data.materials.clear(); o.data.materials.append(mat(f"G{i}",greens[i],emit=0.45))
render("preview_2_healthy_glow.png")
# fading – grey, dim, some leaves dark
for i,o in enumerate(leaves):
    o.data.materials.clear()
    g=0.35 if i%3 else 0.12
    o.data.materials.append(mat(f"Gr{i}",(g,g,g*1.02),emit=0.35 if i%3 else 0.05,ecol=(0.5,0.52,0.5)))
render("preview_3_fading_grey.png")
