import bpy,bmesh
bpy.ops.wm.read_factory_settings(use_empty=True)
src=open('kit_head.py').read()
a=src.index("def newcoll"); b=src.index("parts={}")
g={}
exec("import bpy,bmesh,math\nfrom mathutils import Vector,Matrix\nD=bpy.data\n"+src[a:b]+"\nparts={}\n"+src[src.index("FANS="):src.index("# ---------- base cup")],g)
for k,o in g["parts"].items():
    bm=bmesh.new(); bm.from_mesh(o.data); print(k,sum(1 for e in bm.edges if not e.is_manifold))
