import bpy, time, math
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
g={"PLANT_SRC":"plant_src.py"}
exec(open("kit2_plant.py").read(), g); exec(open("kit3_head.py").read(), g)
for k,v in g["report"].items(): print("PART",k,v)
def bvh(me,M): return BVHTree.FromPolygons([M@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
AS=bpy.data.collections["Mutant Kit v3 (assembled)"]
static=[(o.name,bvh(o.data,o.matrix_world)) for o in AS.objects if o.name.startswith(("v3_planet","v3_cap","v3_plate","v3_cup"))]
res={}
for deg in range(-70,71,10):
    T=[]
    for i,(po,H,Mp,axis,lay) in enumerate(g["PETALS"]):
        T.append(bvh(po.data,H@Matrix.Translation(axis)@Matrix.Rotation(math.radians(deg),4,'Z')@Matrix.Translation(-axis)@Mp))
    hits=[]
    for i in range(len(T)):
        for j in range(i+1,len(T)):
            if T[i].overlap(T[j]): hits.append((i,j))
        for n,t in static:
            if n in ("v3_planet%d"%i,"v3_cap%d"%i): continue
            if T[i].overlap(t): hits.append((i,n))
    res[deg]=hits[:5]
print("COLL",{d:h for d,h in res.items() if h} or "none")
# static gear/collar clashes at rest
st=[(o.name,bvh(o.data,o.matrix_world)) for o in AS.objects if o.name.startswith(("v3_planet","v3_sun"))]
cl=[(a,b) for i,(a,ta) in enumerate(st) for (b,tb) in st[i+1:] if ta.overlap(tb) and not ("sun" in a or "sun" in b)]
print("GEARCLASH",cl[:6])
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/-home-claude/65ae9821-2678-53f3-83c7-88bf473aa3ce/scratchpad/kit/kit4.blend")
