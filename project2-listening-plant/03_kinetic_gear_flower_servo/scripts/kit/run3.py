import bpy, time
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
g={"PLANT_SRC":"plant_src.py"}
exec(open("kit2_plant.py").read(), g)
exec(open("kit2_head.py").read(), g)
print("TIME",round(time.time()-t0))
for k,v in g["report"].items(): print("PART",k,v)
# collisions: petals vs each other + static
import math
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
def bvh(me,M): return BVHTree.FromPolygons([M@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
AS=bpy.data.collections["Mutant Kit (assembled)"]
static=[(o.name,bvh(o.data,o.matrix_world)) for o in AS.objects if not o.name.startswith(("a_petal","a_disk","a_post","a_sun"))]
res={}
for deg in range(-70,71,10):
    T=[]
    for i,(po,H,Mp,axis,lay) in enumerate(g["PETALS"]):
        Rz=Matrix.Translation(axis)@Matrix.Rotation(math.radians(deg),4,'Z')@Matrix.Translation(-axis)
        T.append(bvh(po.data,H@Rz@Mp))
    hits=[]
    for i in range(len(T)):
        for j in range(i+1,len(T)):
            if T[i].overlap(T[j]): hits.append(("p%d"%i,"p%d"%j))
        for n,t in static:
            if n in ("a_planet%d"%i,"a_cap%d"%i): continue
            if T[i].overlap(t): hits.append(("p%d"%i,n))
    if hits: res[deg]=hits[:6]
print("COLL",res if res else "none")
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/-home-claude/65ae9821-2678-53f3-83c7-88bf473aa3ce/scratchpad/kit/kit3.blend")
