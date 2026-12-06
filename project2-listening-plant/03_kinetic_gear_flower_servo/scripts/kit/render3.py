import bpy, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="kit3.blend")
sc=bpy.context.scene
for c in sc.collection.children: c.hide_render=(c.name!="Mutant Kit (assembled)")
for o in sc.collection.objects: o.hide_render=True
def mat(n,col,r=0.45):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Roughness"].default_value=r; return m
W=mat("w",(0.9,0.89,0.86)); G=mat("g",(0.35,0.36,0.38)); O=mat("o",(0.85,0.35,0.1)); K_=mat("k",(0.12,0.12,0.13))
for o in bpy.data.collections["Mutant Kit (assembled)"].objects:
    o.data.materials.clear(); n=o.name
    o.data.materials.append(O if n=="a_disk" else G if ("planet" in n or n in("a_sun","a_plate","a_cup")) else K_ if n=="a_basecup" else W)
    for p in o.data.polygons: p.use_smooth=True
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=50
w=bpy.data.worlds.new("w"); w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.72,0.73,0.75,1); sc.world=w
L=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sc.collection.objects.link(L); L.data.energy=3.5; L.rotation_euler=(0.8,0.2,-0.6)
sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x=900; sc.render.resolution_y=1200
def look(p,t):
    cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
for nm,(p,t) in {"front":((-280,-700,330),(0,-20,170)),"side":((760,-150,260),(0,-20,170))}.items():
    look(p,t); sc.render.filepath="//kit3_%s.png"%nm; bpy.ops.render.render(write_still=True)
