import bpy, time, bmesh
t0=time.time()
g={"PLANT_SRC":"plant_src.py"}
exec(open("kit_plant.py").read(), g)
print("TIME",round(time.time()-t0))
for n,b in g["PARTS"].items():
    nm=sum(1 for e in b.edges if not e.is_manifold)
    xs=[v.co.x for v in b.verts]; ys=[v.co.y for v in b.verts]; zs=[v.co.z for v in b.verts]
    K=g["K"]
    print("PART",n,"faces",len(b.faces),"nm",nm,"isl",len(g["islands"](b)),"mm",[round((max(a)-min(a))*K) for a in (xs,ys,zs)])
print("JOINTS",{k:(tuple(round(c,2) for c in p),tuple(round(c,2) for c in d)) for k,(p,d) in g["JOINTS"].items()})
print("CUTS",[(tuple(round(c,2) for c in p),round(r,2)) for p,r in g["CUTS"]], "NECK_END",tuple(round(c,2) for c in g["NECK_END"]))
# save parts as objects for inspection
c=bpy.data.collections.new("KIT"); bpy.context.scene.collection.children.link(c)
for n,b in g["PARTS"].items():
    me=bpy.data.meshes.new(n); b.to_mesh(me); o=bpy.data.objects.new(n,me); c.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/-home-claude/65ae9821-2678-53f3-83c7-88bf473aa3ce/scratchpad/kit/kit1.blend")
b=g["gather"](["Base_Pad","Base_Puddle","Base_Crown","Base_Plate"])
xs=[v.co.x for v in b.verts]; ys=[v.co.y for v in b.verts]
print("BASEBOX",round((max(xs)-min(xs))*g["K"]),round((max(ys)-min(ys))*g["K"]))
