import bpy, math, mathutils
from mathutils.bvhtree import BVHTree
from mathutils import Matrix, Vector
g={}
exec(open('gearflower.py').read(), g)
ASM=g['ASM']; A=g['A']
def bvh(ob, M):
    me=ob.data; vs=[M@v.co for v in me.vertices]; return BVHTree.FromPolygons(vs,[p.vertices[:] for p in me.polygons])
# static obstacles: planets/collars/posts at each position (as cylinders r=7 for collars, posts as square)
static=[o for o in bpy.data.collections["Gear Flower (assembled view)"].objects if o.name.startswith(("asm_planet","asm_sun","asm_eye","asm_plate","asm_base"))]
sb=[(o.name,bvh(o,o.matrix_world)) for o in static]
worst=[]
for deg in range(-70,71,5):
    trees=[]
    for (po,base,a,layer) in ASM:
        M=Matrix.Translation(base)@Matrix.Rotation(math.radians(deg),4,'Z')@Matrix.Translation(-base)@po.matrix_world
        trees.append((po.name,bvh(po,M)))
    hits=[]
    for i in range(len(trees)):
        for j in range(i+1,len(trees)):
            if trees[i][1].overlap(trees[j][1]): hits.append((trees[i][0],trees[j][0]))
        for n,t in sb:
            own="asm_planet%s"%trees[i][0][-1]
            if n==own: continue
            if trees[i][1].overlap(t): hits.append((trees[i][0],n))
    if hits: worst.append((deg,hits[:4]))
print("COLLISIONS", worst if worst else "none from -70 to +70 deg")
