import bpy, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="tall.blend")
sc=bpy.context.scene
for c in sc.collection.children: c.hide_render=(c.name!="Tall Gear Flower (assembled)")
def mat(n,col,r=0.45):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Roughness"].default_value=r; return m
W=mat("w",(0.92,0.92,0.9)); G=mat("g",(0.12,0.35,0.18)); K=mat("k",(0.05,0.05,0.06),0.6); P=mat("p",(0.45,0.2,0.75)); E=mat("e",(0.85,0.08,0.08),0.3); Gr=mat("gr",(0.35,0.37,0.4))
for o in bpy.data.collections["Tall Gear Flower (assembled)"].objects:
    o.data.materials.clear(); n=o.name
    m = W if ("petal" in n or n=="a_sun" or "crown" in n or "post" in n) else G if ("leaf" in n or "planet" in n) else P if "cap" in n else E if "eye" in n else K if any(s in n for s in ("Stem","neck","con","base","lid","cup")) else Gr
    o.data.materials.append(m)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=50
w=bpy.data.worlds.new("w"); w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.75,0.76,0.78,1); sc.world=w
L=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sc.collection.objects.link(L); L.data.energy=3.5; L.rotation_euler=(0.9,0.1,-0.5)
sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x=900; sc.render.resolution_y=1200
def look(p,t):
    cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
for nm,(p,t) in {"front":((-420,-820,380),(0,-30,210)),"side":((950,-120,300),(0,-30,210))}.items():
    look(p,t); sc.render.filepath="//tall_%s.png"%nm; bpy.ops.render.render(write_still=True)
