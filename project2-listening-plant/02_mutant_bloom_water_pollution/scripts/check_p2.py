import bpy, bmesh, sys
from mathutils import Vector
OUT=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=OUT+"/p2_model.blend")
dg=bpy.context.evaluated_depsgraph_get()
bm=bmesh.new()
for ob in bpy.context.scene.objects:
    if ob.type!='MESH': continue
    eo=ob.evaluated_get(dg); me=eo.to_mesh(); t=bmesh.new(); t.from_mesh(me); t.transform(ob.matrix_world)
    m2=bpy.data.meshes.new("t"); t.to_mesh(m2); t.free(); bm.from_mesh(m2); bpy.data.meshes.remove(m2); eo.to_mesh_clear()
raw=bpy.data.meshes.new("raw"); bm.to_mesh(raw); bm.free()
ob=bpy.data.objects.new("SOLID",raw); bpy.context.scene.collection.objects.link(ob)
rm=ob.modifiers.new("R",'REMESH'); rm.mode='VOXEL'; rm.voxel_size=0.06
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
me=bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); isl=[]
for v0 in bm.verts:
    if v0.index in seen: continue
    st=[v0]; seen.add(v0.index); vs=[v0]
    while st:
        v=st.pop()
        for e in v.link_edges:
            w=e.other_vert(v)
            if w.index not in seen: seen.add(w.index); st.append(w); vs.append(w)
    c=sum((v.co for v in vs),Vector())/len(vs); isl.append((len(vs),[round(x,1) for x in c]))
nm=sum(1 for e in bm.edges if not e.is_manifold)
xs=[v.co.x for v in bm.verts]; ys=[v.co.y for v in bm.verts]; zs=[v.co.z for v in bm.verts]
print("RESULT islands",sorted(isl,key=lambda x:-x[0])[:8],"nonmanifold",nm,"size",round(max(xs)-min(xs),1),round(max(ys)-min(ys),1),round(max(zs)-min(zs),1),"zmin",round(min(zs),2),"faces",len(bm.faces))
