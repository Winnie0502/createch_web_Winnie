import bpy, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="gf.blend")
sc=bpy.context.scene
for c in sc.collection.children:
    c.hide_render = (c.name!="Gear Flower (assembled view)")
def mat(n,col,rough=0.5):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Roughness"].default_value=rough; return m
W=mat("white",(0.9,0.9,0.88),0.45); G=mat("grey",(0.25,0.26,0.28),0.5); R=mat("red",(0.8,0.05,0.05),0.3); O=mat("dark",(0.08,0.08,0.09),0.6)
for o in bpy.data.collections["Gear Flower (assembled view)"].objects:
    o.data.materials.clear()
    if "petal" in o.name: o.data.materials.append(W)
    elif "eye" in o.name: o.data.materials.append(R)
    elif "base" in o.name or "plate" in o.name: o.data.materials.append(O)
    else: o.data.materials.append(G)
    for p in o.data.polygons: p.use_smooth=False
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=50
def look(pos,tgt):
    cam.location=pos; d=Vector(tgt)-Vector(pos); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
for nm,(pos,tgt) in {"hero":((330,-420,330),(0,0,60)),"top":((0,-60,520),(0,0,60))}.items():
    look(pos,tgt)
    sc.render.engine='BLENDER_EEVEE'
    w=bpy.data.worlds.new("w"); w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.6,0.62,0.65,1); sc.world=w
    L=bpy.data.objects.get("sun") or bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN'))
    if L.name not in sc.collection.objects: sc.collection.objects.link(L)
    L.data.energy=4; L.rotation_euler=(0.6,0.2,0.8)
    sc.render.resolution_x=1200; sc.render.resolution_y=900
    sc.render.filepath=f"//asm_{nm}.png"; bpy.ops.render.render(write_still=True)
