import bpy, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="kit4.blend")
sc=bpy.context.scene
for c in sc.collection.children: c.hide_render=(c.name!="Mutant Kit v3 (assembled)")
for o in sc.collection.objects: o.hide_render=True
def mat(n,col,r=0.45):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Roughness"].default_value=r; return m
W=mat("w",(0.9,0.89,0.86)); G=mat("g",(0.35,0.36,0.38)); O=mat("o",(0.85,0.35,0.1)); K_=mat("k",(0.12,0.12,0.13))
for o in bpy.data.collections["Mutant Kit v3 (assembled)"].objects:
    o.data.materials.clear(); n=o.name
    o.data.materials.append(mat("leafg",(0.25,0.45,0.25)) if "leaf" in n else O if n=="v3_disk" else G if ("planet" in n or n in("v3_sun","v3_plate","v3_cup")) else K_ if n=="v3_basecup" else W)
    for p in o.data.polygons: p.use_smooth=True
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=50
w=bpy.data.worlds.new("w"); w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.72,0.73,0.75,1); sc.world=w
L=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sc.collection.objects.link(L); L.data.energy=3.5; L.rotation_euler=(0.8,0.2,-0.6)
sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x=900; sc.render.resolution_y=1200
def look(p,t):
    cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
for nm,(p,t) in {"front":((-330,-760,300),(0,-20,140)),"side":((820,-150,240),(0,-20,140))}.items():
    look(p,t); sc.render.filepath="//kit4_%s.png"%nm; bpy.ops.render.render(write_still=True)
