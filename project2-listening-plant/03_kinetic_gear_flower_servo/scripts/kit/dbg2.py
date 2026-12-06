import bpy,bmesh,json
bpy.ops.wm.read_factory_settings(use_empty=True)
src=open('kit_head.py').read()
a=src.index("def newcoll"); b=src.index("parts={}")
g={}
exec("import bpy,bmesh,math\nfrom mathutils import Vector,Matrix\nD=bpy.data\n"+src[a:b],g)
F=json.load(open('fans.json'))
for k,lp in enumerate(F):
    o=g["extrude"]("t%d"%k,[[tuple(p) for p in lp[0]]]+[[tuple(p) for p in h] for h in lp[1:]],3.0)
    bm=bmesh.new(); bm.from_mesh(o.data); bad=[e for e in bm.edges if not e.is_manifold]
    print(k,len(bad),[tuple(round(c,1) for c in ((e.verts[0].co+e.verts[1].co)/2)) for e in bad[:3]], len(lp)-1)
