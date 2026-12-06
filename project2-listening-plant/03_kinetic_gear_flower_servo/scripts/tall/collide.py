import bpy, math
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
def bvh(me,M): return BVHTree.FromPolygons([M@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
P=g['PETALS']; AS=bpy.data.collections["Tall Gear Flower (assembled)"]
static=[(o.name,bvh(o.data,o.matrix_world)) for o in AS.objects if not o.name.startswith("a_petal")]
res={}
for deg in range(-70,71,5):
    T=[]
    for i,(po,H,Mp,axis,lay) in enumerate(P):
        Rz=Matrix.Translation(axis)@Matrix.Rotation(math.radians(deg),4,'Z')@Matrix.Translation(-axis)
        T.append(bvh(po.data,H@Rz@Mp))
    hits=[]
    for i in range(len(T)):
        for j in range(i+1,len(T)):
            if T[i].overlap(T[j]): hits.append(("p%d"%i,"p%d"%j))
        for n,t in static:
            if n in ("a_planet%d"%i,"a_cap%d"%i): continue
            if T[i].overlap(t): hits.append(("p%d"%i,n))
    if hits: res[deg]=hits[:5]
print("COLL",res if res else "none")
