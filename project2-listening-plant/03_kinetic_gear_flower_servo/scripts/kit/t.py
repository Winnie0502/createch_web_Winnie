import bpy, os
us=bpy.context.scene.unit_settings; us.system='METRIC'; us.scale_length=0.001; us.length_unit='MILLIMETERS'
EXPORT_DIR="/tmp/claude-0/-home-claude/65ae9821-2678-53f3-83c7-88bf473aa3ce/scratchpad/kit/test_stl"
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
OUT="."
INSIDE_BLENDER_UI = False
random.seed(31)
sc=bpy.context.scene
col=bpy.data.collections.get('_kit_tmp') or bpy.data.collections.new('_kit_tmp')
if col.name not in sc.collection.children: sc.collection.children.link(col)

M_PORC=M_PINK=M_RG=M_BLOOD=M_PUPIL=M_DIMPLE=M_FLOR=M_SUN=None
H=Vector((0,-0.9,33.0)); HN=Vector((0,-1.25,1)).normalized()
OBJS=[]
def mk(name,bm,m,subd=1,solid=0.0,offset=0.0,smooth=True):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=smooth
    ob=bpy.data.objects.new(name,me); col.objects.link(ob)
    if solid: md=ob.modifiers.new("Thickness",'SOLIDIFY'); md.thickness=solid; md.offset=offset
    if subd: md=ob.modifiers.new("Subd",'SUBSURF'); md.levels=subd; md.render_levels=subd
    OBJS.append(ob); return ob
def basis(x,y,z,o): return Matrix(((x.x,y.x,z.x,o.x),(x.y,y.y,z.y,o.y),(x.z,y.z,z.z,o.z),(0,0,0,1)))
def frame_yz(fwd,up,o):
    y=fwd.normalized(); z=(up-y*y.dot(up))
    if z.length<1e-4: z=y.orthogonal()
    z.normalize(); x=y.cross(z); return basis(x,y,z,o)
def catmull(ctrl,n):
    c=[ctrl[0]+(ctrl[0]-ctrl[1])]+list(ctrl)+[ctrl[-1]+(ctrl[-1]-ctrl[-2])]
    segs=len(ctrl)-1; out=[]
    for k in range(n+1):
        x=k/n*segs; i=min(int(x),segs-1); t=x-i
        p0,p1,p2,p3=c[i],c[i+1],c[i+2],c[i+3]
        out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    return out
def tube_bm(pts,ab,up=Vector((0,-1,0)),nring=12,bm=None):
    bm=bm or bmesh.new(); n=len(pts)-1; rings=[]; fr=[]
    for i,pt in enumerate(pts):
        t=i/n; T=(pts[min(i+1,n)]-pts[max(i-1,0)]).normalized(); B=up.cross(T)
        if B.length<1e-3: B=Vector((1,0,0)).cross(T)
        B.normalize(); N=T.cross(B).normalized(); a,b=ab(t); fr.append((pt,T,B,N,a,b))
        rings.append([bm.verts.new(pt+B*a*math.cos(2*math.pi*k/nring)+N*b*math.sin(2*math.pi*k/nring)) for k in range(nring)])
    for i in range(n):
        for k in range(nring): bm.faces.new((rings[i][k],rings[i][(k+1)%nring],rings[i+1][(k+1)%nring],rings[i+1][k]))
    for r,rev in ((rings[0],True),(rings[-1],False)):
        c=bm.verts.new(sum((v.co for v in r),Vector())/nring)
        for k in range(nring): bm.faces.new((r[(k+1)%nring],r[k],c) if rev else (r[k],r[(k+1)%nring],c))
    return bm,fr
def sph(bm,c,r,sc=(1,1,1),M_=None,seg=22,ring=14):
    mx=(M_ if M_ is not None else Matrix.Translation(c))@Matrix.Diagonal((*sc,1))
    return bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=ring,radius=r,matrix=mx)["verts"]
def cone(bm,base,d,r,L,tip=0.06,seg=8):
    d=d.normalized(); Mx=frame_yz(d.orthogonal(),d,base+d*L*0.5)
    bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=True,segments=seg,radius1=r,radius2=tip,depth=L,matrix=Mx)
def grid(bm,f,nu,nv,M,mi=0):
    vs=[[bm.verts.new(M@Vector(f(i/nu,j/nv))) for i in range(nu+1)] for j in range(nv+1)]
    for j in range(nv):
        for i in range(nu):
            fc=bm.faces.new((vs[j][i],vs[j][i+1],vs[j+1][i+1],vs[j+1][i])); fc.material_index=mi

bm=bmesh.new()
bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=64,radius1=6.2,radius2=5.6,depth=0.9,matrix=Matrix.Translation((0,0,0.45)))
mk("Base_Pad",bm,M_BLOOD,subd=1)
bm=bmesh.new()
sph(bm,Vector((0,0,0.8)),4.6,sc=(1,1,0.28),seg=48,ring=20)
mk("Base_Puddle",bm,M_BLOOD,subd=1)
bm=bmesh.new()
for k in range(16):
    a=2*math.pi*k/16+random.uniform(-0.06,0.06); out=Vector((math.cos(a),math.sin(a),0)); r0=4.9
    h=random.uniform(1.6,3.3); lean=random.uniform(0.8,1.5)
    p0=out*r0+Vector((0,0,0.7))
    pts=catmull([p0,p0+out*lean*0.5+Vector((0,0,h*0.55)),p0+out*lean*1.6+Vector((0,0,h))],16)
    _,fr=tube_bm(pts,lambda t:(0.55-0.27*t,0.55-0.27*t),nring=10,bm=bm)
    sph(bm,fr[-1][0]+fr[-1][1]*0.25,random.uniform(0.42,0.56),seg=14,ring=10)
mk("Base_Crown",bm,M_BLOOD,subd=1)

spine=catmull([Vector(c) for c in [(0,0,0.9),(0.7,0,8),(-0.8,0,16),(0.5,-0.3,24),(0,-0.6,30.5)]],100)
def sp(t): return spine[min(100,max(0,int(round(t*100))))]
bm=bmesh.new(); pup=bmesh.new(); NL=30; EYES={7:Vector((0.5,-1,0.1)),15:Vector((-0.55,-1,0.05)),21:Vector((0.45,-1,0.15))}
for i in range(NL):
    t=i/(NL-1); c=sp(t)+Vector((0.28*math.cos(i*2.3),0.22*math.sin(i*2.3),0))
    r=(1.55-0.75*t)*(0.92+0.12*math.sin(i*1.9))
    if i in EYES: r*=1.35
    vs=sph(bm,c,r,sc=(1,1,0.72))
    if i in EYES:
        e=EYES[i].normalized(); ca=math.cos(0.8)
        for v in vs:
            d=v.co-c; dn=d.normalized(); cs=dn.dot(e)
            if cs>ca:
                k=(cs-ca)/(1-ca); v.co=c+dn*d.length*(1-0.38*k)
                for f in v.link_faces: f.material_index=1
        sph(pup,c+e*r*0.6,r*0.3,seg=16,ring=10)
mk("Stem_Pearls",bm,[M_PORC,M_DIMPLE])
mk("Stem_Pupils",pup,M_PUPIL)

bm=bmesh.new()
for j in range(5):
    ph=j*2*math.pi/5; top=random.uniform(11,21); pts=[]
    N=160
    for k in range(N+1):
        t=k/N; z=0.9+t*(top-0.9); c=sp((z-0.9)/29.6)
        br=(1.55-0.75*(z/30))
        R=br*0.85+1.5*abs(math.sin(math.pi*t*2.0+ph*0.3))*(1-t)  # dips back into the pearls -> fused contact points
        a=ph+t*(1.3+0.15*j)*2*math.pi
        pts.append(Vector((c.x+math.cos(a)*R,c.y+math.sin(a)*R*0.9,z)))
    pts[0]=Vector((math.cos(ph)*3.6,math.sin(ph)*3.6,0.7))
    tube_bm(pts,lambda t:(0.27,0.27),nring=10,bm=bm)
mk("Veins",bm,M_RG,subd=0)

def mouth(name,pos,fwd,size,open_deg,seed,stalk_t):
    rr=random.Random(seed); A=frame_yz(fwd,Vector((0,0,1)),pos)
    R=size; Wd=size*0.95; bul=size*0.4; half=math.radians(open_deg)/2
    def rot(sign,p):
        a=sign*half; return Vector((p.x,p.y*math.cos(a)-p.z*math.sin(a),p.y*math.sin(a)+p.z*math.cos(a)))
    def lobe(sign):
        def f(u,v):
            s=u*2-1; e=Wd*max(0.0,1-s*s)**0.5
            return tuple(rot(sign,Vector((R*s,e*v+0.12,sign*bul*math.sin(math.pi*v)*max(0,1-s*s)**0.6))))
        return f
    bm=bmesh.new()
    for sign in (1,-1): grid(bm,lobe(sign),14,8,A,0)
    mk(name,bm,M_RG,solid=0.36)
    bs=bmesh.new(); bt=bmesh.new()
    for sign in (1,-1):
        for i in range(11):
            s=-0.88+1.76*i/10; e=Wd*max(0,1-s*s)**0.5
            rim=rot(sign,Vector((R*s,e+0.12,0))); d=A.to_3x3()@rot(sign,Vector((s*0.55,0.6,sign*0.95)))
            cone(bs,A@rim-d.normalized()*0.15,d,0.19,size*rr.uniform(0.5,0.7)+0.15)
        for i in range(5):
            s=-0.6+1.2*i/4; e=Wd*max(0,1-s*s)**0.5
            p=rot(sign,Vector((R*s,e*0.86+0.12,-sign*0.05))); d=A.to_3x3()@rot(sign,Vector((0,0.2,-sign)))
            cone(bt,A@p-d.normalized()*0.12,d,0.18,0.5,tip=0.07)
    mk(name+"_Cilia",bs,M_RG,subd=0)
    mk(name+"_Teeth",bt,M_PORC,subd=0)
    hinge=pos-fwd.normalized()*0.3
    bm=bmesh.new(); sph(bm,hinge,size*0.36,sc=(1.15,1,0.9)); mk(name+"_Hinge",bm,M_PORC)
    c=sp(stalk_t); mid=(c+hinge)/2+Vector((0,-0.5,1.2))
    bm,_=tube_bm(catmull([c,mid,hinge],20),lambda t:(0.5-0.12*t,0.5-0.12*t)); mk(name+"_Stalk",bm,M_PORC)
mouth("Mouth_L",Vector((-6.4,-2.6,12.0)),Vector((-0.8,-1,0.35)),2.1,44,1,0.33)
mouth("Mouth_R",Vector((6.6,-2.4,18.5)),Vector((0.8,-1,0.4)),2.0,40,2,0.52)
mouth("Mouth_S",Vector((-5.2,-2.4,25.8)),Vector((-0.7,-1,0.6)),1.5,34,3,0.80)

def frond(name,ctrl,width,teeth,m):
    pts=catmull([Vector(c) for c in ctrl],60); bm=bmesh.new(); L=[];R=[]
    up=Vector((0,-1,0))
    for i,pt in enumerate(pts):
        t=i/60; T=(pts[min(i+1,60)]-pts[max(i-1,0)]).normalized(); B=up.cross(T).normalized()
        w=width*(1-t)**0.8+0.18
        tooth=0.0
        ph=(t*teeth)%1.0
        if 0.05<t<0.95: tooth=(0.35*(1-t)+0.18)*max(0,1-ph*2.2)
        L.append(pt+B*(w+tooth)); R.append(pt-B*(w+tooth*0.9))
    vs=[(bm.verts.new(a),bm.verts.new(b)) for a,b in zip(L,R)]
    for i in range(60): bm.faces.new((vs[i][0],vs[i+1][0],vs[i+1][1],vs[i][1]))
    mk(name,bm,m,subd=0,solid=0.36,smooth=False)
frond("Frond_L",[(-0.6,0,15),(-4,-0.6,17.5),(-7.5,-1.0,21.5),(-9.5,-1.2,26)],0.5,8,M_PINK)
frond("Frond_R",[(0.6,0,19.5),(4,-0.6,22),(7,-1.0,26),(9,-1.2,30)],0.45,8,M_RG)

import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
D = bpy.data
K = 6.5                                # mm per design unit -> plant ~30 cm with the head
PIN_R = 1.0 / K                        # 2.0 mm holes for 1.75 mm filament pins
def obj(n): return D.objects[n]
def replace_mesh(name, bm):
    ob = obj(name); old = ob.data; me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in old.materials: me.materials.append(m)
    ob.data = me; D.meshes.remove(old); return ob

def beadr(t): return 2.35 - 0.85 * t
bm = bmesh.new(); pup = bmesh.new(); NL = 30
EYES = {7: Vector((0.5, -1, 0.1)), 15: Vector((-0.55, -1, 0.05)), 21: Vector((0.45, -1, 0.15))}
PEARL_Z = []
for i in range(NL):
    t = i / (NL - 1); c = sp(t) + Vector((0.12 * math.cos(i * 2.3), 0.1 * math.sin(i * 2.3), 0))
    r = beadr(t) * (0.95 + 0.08 * math.sin(i * 1.9))
    if i in EYES: r *= 1.25
    PEARL_Z.append((c.z, r, c.copy()))
    vs = sph(bm, c, r, sc=(1, 1, 0.75))
    if i in EYES:
        e = EYES[i].normalized(); ca = math.cos(0.8)
        for v in vs:
            d = v.co - c; dn = d.normalized(); cs = dn.dot(e)
            if cs > ca:
                k = (cs - ca) / (1 - ca); v.co = c + dn * d.length * (1 - 0.38 * k)
        sph(pup, c + e * r * 0.6, r * 0.3, seg=16, ring=10)
replace_mesh("Stem_Pearls", bm); replace_mesh("Stem_Pupils", pup)
core_pts = [Vector((0, 0, 0.3))] + spine
bm, _ = tube_bm(core_pts, lambda t: (1.55 - 0.5 * t, 1.55 - 0.5 * t), nring=16)
mk("Stem_Core", bm, M_PORC, subd=0)
random.seed(7); bm = bmesh.new()
for j in range(5):
    ph = j * 2 * math.pi / 5; top = random.uniform(11, 21); pts = []; N = 160
    for k in range(N + 1):
        t = k / N; z = 0.9 + t * (top - 0.9); c = sp((z - 0.9) / 29.6); br = beadr(z / 30)
        R = br * 0.85 + 1.4 * abs(math.sin(math.pi * t * 2.0 + ph * 0.3)) * (1 - t)
        a = ph + t * (1.3 + 0.15 * j) * 2 * math.pi
        pts.append(Vector((c.x + math.cos(a) * R, c.y + math.sin(a) * R * 0.9, z)))
    pts[0] = Vector((math.cos(ph) * 3.8, math.sin(ph) * 3.8, 0.7))
    tube_bm(pts, lambda t: (0.34, 0.34), nring=10, bm=bm)
replace_mesh("Veins", bm)
BF = 0.63
for n in ("Base_Pad", "Base_Puddle", "Base_Crown"):
    obj(n).matrix_world = Matrix.Diagonal((1.5 * BF, 1.5 * BF, 1.2, 1)) @ obj(n).matrix_world
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=128, radius1=9.6 * BF, radius2=9.1 * BF, depth=1.1, matrix=Matrix.Translation((0, 0, 0.35)))
mk("Base_Plate", bm, M_BLOOD, subd=0)
dg = bpy.context.evaluated_depsgraph_get()
for k in ("L", "R", "S"):
    lobe = obj("Mouth_" + k); eo = lobe.evaluated_get(dg); me = eo.to_mesh()
    pts = [lobe.matrix_world @ v.co for v in me.vertices]; eo.to_mesh_clear()
    c = sum(pts, Vector()) / len(pts); bm = bmesh.new()
    for p in pts: bm.verts.new(c + (p - c) * 0.8)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    mk("Mouth_%s_Tongue" % k, bm, M_PORC, subd=0)

top = sp(1.0)
NECK_END = top + Vector((0, 0, 1.0)) + HN * 2.4
neck_path = catmull([top - Vector((0, 0, 1.5)), top, top + Vector((0, 0, 1.0)), NECK_END], 24)
bm, _ = tube_bm(neck_path, lambda t: (1.05, 1.05), nring=20)
mk("New_Neck", bm, M_PORC, subd=0)
SPIGOT_R = 6.0 / K; SPIGOT_L = 10.0 / K       # plugs into the head cup

def gather(names):
    dg = bpy.context.evaluated_depsgraph_get(); out = bmesh.new()
    for n in names:
        ob = obj(n); eo = ob.evaluated_get(dg); me = eo.to_mesh()
        t = bmesh.new(); t.from_mesh(me); t.transform(ob.matrix_world)
        m2 = D.meshes.new("tmp"); t.to_mesh(m2); t.free(); out.from_mesh(m2); D.meshes.remove(m2); eo.to_mesh_clear()
    return out
def voxel(bm, vs=0.045, keep_min=2000):
    me = D.meshes.new("vx"); bm.to_mesh(me); bm.free(); ob = D.objects.new("vx", me); bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("r", 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = vs
    dg = bpy.context.evaluated_depsgraph_get(); m2 = D.meshes.new_from_object(ob.evaluated_get(dg))
    D.objects.remove(ob, do_unlink=True); D.meshes.remove(me)
    out = bmesh.new(); out.from_mesh(m2); D.meshes.remove(m2)
    drop_small(out, keep_min); return out
def islands(bm):
    bm.verts.ensure_lookup_table(); seen = set(); res = []
    for v0 in bm.verts:
        if v0.index in seen: continue
        st = [v0]; seen.add(v0.index); vs = [v0]
        while st:
            v = st.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen: seen.add(w.index); st.append(w); vs.append(w)
        res.append(vs)
    return res
def drop_small(bm, keep_min):
    isl = islands(bm)
    bmesh.ops.delete(bm, geom=[v for i in isl if len(i) < keep_min for v in i], context='VERTS')
def cut(bm, co, no, keep_positive=True):
    """cut a closed mesh with a plane and cap it"""
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no,
                               clear_inner=keep_positive, clear_outer=not keep_positive)
    edges = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if edges: bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm
def copy_bm(bm):
    me = D.meshes.new("c"); bm.to_mesh(me); out = bmesh.new(); out.from_mesh(me); D.meshes.remove(me); return out
def bm_to_obj(name, bm, coll):
    me = D.meshes.new(name); bm.to_mesh(me); bm.free(); ob = D.objects.new(name, me); coll.objects.link(ob); return ob

STEM_SET = ["Stem_Pearls", "Stem_Pupils", "Stem_Core", "Veins", "New_Neck"]
stem_bvh_bm = voxel(gather(["Stem_Pearls", "Stem_Core", "Veins"]), 0.08, 3000)   # one closed outer surface
stem_bvh = BVHTree.FromBMesh(stem_bvh_bm)
def inside_stem(p):
    loc, nrm, idx, d = stem_bvh.find_nearest(p)
    return loc is not None and (p - loc).dot(nrm) < 0
def exit_point(path):
    """first point along a path (starting inside the stem) that is clearly outside it"""
    for i, p in enumerate(path):
        if not inside_stem(p):
            j = min(i + 3, len(path) - 2)
            return path[j], (path[j + 1] - path[j - 1]).normalized()
    return path[len(path) // 2], (path[-1] - path[0]).normalized()

JOINTS = {}           # name -> (point, direction) in design units
MOUTHS = {"L": (Vector((-6.4, -2.6, 12.0)), Vector((-0.8, -1, 0.35)), 2.1, 0.33),
          "R": (Vector((6.6, -2.4, 18.5)), Vector((0.8, -1, 0.4)), 2.0, 0.52),
          "S": (Vector((-5.2, -2.4, 25.8)), Vector((-0.7, -1, 0.6)), 1.5, 0.80)}
for k, (pos, fwd, size, st) in MOUTHS.items():
    hinge = pos - fwd.normalized() * 0.3; c = sp(st); mid = (c + hinge) / 2 + Vector((0, -0.5, 1.2))
    JOINTS["Mouth_" + k] = exit_point(catmull([c, mid, hinge], 60))
FRONDS = {"Frond_L": [(-0.6, 0, 15), (-4, -0.6, 17.5), (-7.5, -1.0, 21.5), (-9.5, -1.2, 26)],
          "Frond_R": [(0.6, 0, 19.5), (4, -0.6, 22), (7, -1.0, 26), (9, -1.2, 30)]}
for n, ctrl in FRONDS.items():
    JOINTS[n] = exit_point(catmull([Vector(c) for c in ctrl], 60))
    p, d = JOINTS[n]           # a round boss around the joint so the thin blade can take a pin
    bm = bmesh.new(); Mx = frame_yz(d.orthogonal(), d, p)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=3.2 / K, radius2=2.6 / K, depth=9.0 / K, matrix=Mx)
    mk(n + "_Boss", bm, M_PORC, subd=0)

PARTS = {}            # name -> bmesh (design units)
stubs = []
for k in MOUTHS:
    names = ["Mouth_" + k, "Mouth_%s_Cilia" % k, "Mouth_%s_Teeth" % k, "Mouth_%s_Hinge" % k, "Mouth_%s_Tongue" % k, "Mouth_%s_Stalk" % k]
    full = voxel(gather(names), 0.035, 500)
    p, d = JOINTS["Mouth_" + k]
    stubs.append(cut(copy_bm(full), p, d, keep_positive=False))
    PARTS["Mouth_" + k] = cut(full, p, d, keep_positive=True)
for n in FRONDS:
    full = voxel(gather([n, n + "_Boss"]), 0.035, 500)
    p, d = JOINTS[n]
    stubs.append(cut(copy_bm(full), p, d, keep_positive=False))
    PARTS[n] = cut(full, p, d, keep_positive=True)

allb = gather(STEM_SET + ["Base_Pad", "Base_Puddle", "Base_Crown", "Base_Plate"])
for s in stubs:
    me = D.meshes.new("s"); s.to_mesh(me); allb.from_mesh(me); D.meshes.remove(me)
Mx = frame_yz(HN.orthogonal(), HN, NECK_END + HN * (SPIGOT_L / 2 - 0.15))
bmesh.ops.create_cone(allb, cap_ends=True, cap_tris=False, segments=40, radius1=SPIGOT_R, radius2=SPIGOT_R, depth=SPIGOT_L + 0.3, matrix=Mx)
stem = voxel(allb, 0.045, 3000)
cut(stem, (0, 0, 0.15), (0, 0, 1), True)                       # flat bottom
for v in stem.verts: v.co.z -= 0.15
def pearl_near(z):
    return min(PEARL_Z, key=lambda q: abs(q[0] - z))
Z1 = pearl_near(11.0)[0] - 0.15; Z2 = pearl_near(21.5)[0] - 0.15
SLICES = [("Plant_1_Base", None, Z1), ("Plant_2_Middle", Z1, Z2), ("Plant_3_Top", Z2, None)]
for name, lo, hi in SLICES:
    b = copy_bm(stem)
    if lo is not None: cut(b, (0, 0, lo), (0, 0, 1), True)
    if hi is not None: cut(b, (0, 0, hi), (0, 0, 1), False)
    drop_small(b, 3000)
    PARTS[name] = b
CUTS = []
for z in (Z1, Z2):
    c = pearl_near(z + 0.15)[2]; CUTS.append((Vector((c.x, c.y, z)), pearl_near(z + 0.15)[1]))


import bpy, bmesh, math, os
from mathutils import Vector, Matrix
D=bpy.data
def newcoll(n):
    c=D.collections.get(n)
    if c:
        for o in list(c.objects):
            me=o.data; D.objects.remove(o,do_unlink=True)
            if me and me.users==0: D.meshes.remove(me)
    else:
        c=D.collections.new(n); bpy.context.scene.collection.children.link(c)
    return c
C=newcoll("Mutant Kit (print parts)"); AS=newcoll("Mutant Kit (assembled)")
M=2.0; ZS,ZP=30,12; GT=8.0; A=(ZS+ZP)*M/2+0.25; NP=8
R=48.5; WALL=4.0; ZPL=36.0; PLATE_T=4.0; BOSS=0.6
PIN=6.0; BORE=6.6; POSTS=10.0; ROOT_T=6.0; POST_H=ROOT_T+0.4
COL_A,COL_B=1.0,9.0; CAP_GAP=0.4
TAB_Z=ZPL+BOSS-8.9; SBC=5.35; TABH=27.8
STEM_AF,STEM_IN=18.0,13.0; CON_AF,CON_BORE,CON_L=12.6,8.6,24.0; SEG_L=95.0
BASE_H=40.0
PEG_R=R-WALL/2
def circle(r,n=64,cx=0,cy=0): return [(cx+r*math.cos(2*math.pi*i/n),cy+r*math.sin(2*math.pi*i/n)) for i in range(n)]
def hexagon(af,cx=0,cy=0,rot=0):
    rr=af/math.sqrt(3); return [(cx+rr*math.cos(rot+math.pi/6+k*math.pi/3),cy+rr*math.sin(rot+math.pi/6+k*math.pi/3)) for k in range(6)]
def rect(sx,sy,cx=0,cy=0): return [(cx-sx/2,cy-sy/2),(cx+sx/2,cy-sy/2),(cx+sx/2,cy+sy/2),(cx-sx/2,cy+sy/2)]
def clean(me):
    bm=bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=0.01)
    bmesh.ops.dissolve_degenerate(bm,edges=bm.edges[:],dist=0.01)
    b=[e for e in bm.edges if not e.is_manifold]
    if b: bmesh.ops.holes_fill(bm,edges=b)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.to_mesh(me); bm.free()
def mesh_obj(name,bm):
    me=D.meshes.new(name); bm.to_mesh(me); bm.free(); ob=D.objects.new(name,me); C.objects.link(ob); return ob
def extrude(name,loops,h,z0=0.0):
    cu=D.curves.new(name+"_cu",'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=h/2; cu.resolution_u=1
    for lp in loops:
        sp=cu.splines.new('POLY'); sp.points.add(len(lp)-1)
        for p,(x,y) in zip(sp.points,lp): p.co=(x,y,0,1)
        sp.use_cyclic_u=True
    t=D.objects.new(name+"_t",cu); C.objects.link(t)
    me=D.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    D.objects.remove(t,do_unlink=True); D.curves.remove(cu)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-4)
    bmesh.ops.translate(bm,verts=bm.verts[:],vec=(0,0,z0+h/2)); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    me.name=name; ob=D.objects.new(name,me); C.objects.link(ob); return ob
def cyl(n,r,h,z0=0,x=0,y=0,seg=48): return extrude(n,[circle(r,seg,x,y)],h,z0)
def box(n,sx,sy,h,z0=0,x=0,y=0): return extrude(n,[rect(sx,sy,x,y)],h,z0)
def boolean(t,others,op):
    for o in others:
        md=t.modifiers.new("b",'BOOLEAN'); md.operation=op; md.solver='EXACT'; md.object=o
        me=D.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        t.modifiers.remove(md); old=t.data; t.data=me; D.meshes.remove(old)
        om=o.data; D.objects.remove(o,do_unlink=True); D.meshes.remove(om)
    clean(t.data); t.data.name=t.name; return t
def gear_outline(Z,m=M,pa=math.radians(20),bl=0.3,nf=7):
    r=Z*m/2; rb=r*math.cos(pa); ra=r+m; rf=r-1.25*m; inv=lambda a: math.tan(a)-a
    def psi(rho): rho=max(rho,rb); return math.pi/(2*Z)-bl/(4*r)+inv(pa)-inv(math.acos(rb/rho))
    r0=max(rb,rf); pts=[]
    for k in range(Z):
        th=2*math.pi*k/Z; pts.append((rf*math.cos(th-psi(r0)),rf*math.sin(th-psi(r0))))
        rs=[r0+(ra-r0)*i/nf for i in range(nf+1)]
        for rho in rs: a=th-psi(rho); pts.append((rho*math.cos(a),rho*math.sin(a)))
        for rho in reversed(rs): a=th+psi(rho); pts.append((rho*math.cos(a),rho*math.sin(a)))
        pts.append((rf*math.cos(th+psi(r0)),rf*math.sin(th+psi(r0)))); a=th+math.pi/Z; pts.append((rf*math.cos(a),rf*math.sin(a)))
    return pts
def hex_pipe(name,path,af_o,af_i):
    """hollow hex tube along a 3D path lying in the XY plane, flat face down (prints without support)"""
    bm=bmesh.new(); n=len(path); B=Vector((0,0,1)); O=[];I=[]
    for i,p in enumerate(path):
        T=(path[min(i+1,n-1)]-path[max(i-1,0)]).normalized(); N=B.cross(T).normalized()
        ro=af_o/math.sqrt(3); ri=af_i/math.sqrt(3)
        O.append([bm.verts.new(p+N*ro*math.cos(k*math.pi/3)+B*ro*math.sin(k*math.pi/3)) for k in range(6)])
        I.append([bm.verts.new(p+N*ri*math.cos(k*math.pi/3)+B*ri*math.sin(k*math.pi/3)) for k in range(6)])
    for i in range(n-1):
        for k in range(6):
            k2=(k+1)%6
            bm.faces.new((O[i][k],O[i][k2],O[i+1][k2],O[i+1][k]))
            bm.faces.new((I[i][k],I[i+1][k],I[i+1][k2],I[i][k2]))
    for k in range(6):
        k2=(k+1)%6
        bm.faces.new((O[0][k2],O[0][k],I[0][k],I[0][k2]))
        bm.faces.new((O[-1][k],O[-1][k2],I[-1][k2],I[-1][k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    zmin=min(v.co.z for v in bm.verts); bmesh.ops.translate(bm,verts=bm.verts[:],vec=(0,0,-zmin))
    return mesh_obj(name,bm), -zmin


TUBE_IN=6.2
parts={}
def to_obj(name,bm):
    bmesh.ops.scale(bm,vec=(K,K,K),verts=bm.verts[:])
    return mesh_obj(name,bm)
def pin(name,p,d,depth=8.0,r=1.0):
    d=d.normalized(); bm=bmesh.new(); z=Vector((0,0,1)); q=z.rotation_difference(d).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=16,radius1=r,radius2=r,depth=2*depth,matrix=Matrix.Translation(p)@q)
    return mesh_obj(name,bm)
def decimate(ob,target):
    n=len(ob.data.polygons)
    if n<=target: return
    md=ob.modifiers.new("d",'DECIMATE'); md.ratio=target/n
    me=D.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.remove(md)
    old=ob.data; ob.data=me; D.meshes.remove(old); me.name=ob.name
P={}
for n,b in PARTS.items():
    P[n]=to_obj(n,b); decimate(P[n],60000 if n.startswith("Plant") else 25000)
for (c,r),(lo,hi) in zip(CUTS,(("Plant_1_Base","Plant_2_Middle"),("Plant_2_Middle","Plant_3_Top"))):
    off=min(0.42*r*K,5.0)
    for s in (-1,1):
        cp=Vector((c.x*K+s*off,c.y*K,c.z*K))
        for n in (lo,hi): boolean(P[n],[pin("ph",cp,Vector((0,0,1)))],'DIFFERENCE')
host={}
for n,(p,d) in JOINTS.items():
    z=p.z
    host[n]="Plant_1_Base" if z<CUTS[0][0].z else ("Plant_2_Middle" if z<CUTS[1][0].z else "Plant_3_Top")
    for m in (n,host[n]): boolean(P[m],[pin("ph",p*K,d,7.0)],'DIFFERENCE')
for n in P: parts[n]=P[n]
sun=extrude("Sun_Gear",[gear_outline(ZS),circle(3.1,32)],GT)
boolean(sun,[box("x1",36,7.6,3.2,-0.2),box("x2",7.6,36,3.2,-0.2),cyl("x3",4.6,4.2,-0.2)],'DIFFERENCE'); parts["Sun_Gear"]=sun
def planet(name,collar):
    g=extrude(name,[gear_outline(ZP),circle(BORE/2,32)],GT)
    c=extrude(name+"c",[circle(7.5,48),circle(BORE/2,32)],collar+0.3,GT-0.3)
    p=extrude(name+"p",[[(math.cos(math.pi/4+k*math.pi/2)*POSTS/math.sqrt(2),math.sin(math.pi/4+k*math.pi/2)*POSTS/math.sqrt(2)) for k in range(4)],circle(BORE/2,32)],POST_H+0.3,GT+collar-0.3)
    return boolean(g,[c,p],'UNION')
parts["Planet_A_x4"]=planet("Planet_A_x4",COL_A); parts["Planet_B_x4"]=planet("Planet_B_x4",COL_B)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=32,v_segments=16,radius=6.2,matrix=Matrix.Diagonal((1,1,0.8,1)))
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if not e.is_manifold])
cap=mesh_obj("Cap_x8",bm); boolean(cap,[cyl("ch",PIN/2-0.05,3.7,-0.1,seg=32)],'DIFFERENCE'); parts["Cap_x8"]=cap
PEGA=[math.radians(a) for a in (22.5,157.5,292.5)]
pl=extrude("Hub_Plate",[circle(R,128),circle(20,64)]+[circle(1.6,20,PEG_R*math.cos(a),PEG_R*math.sin(a)) for a in PEGA],PLATE_T)
adds=[]
for i in range(NP):
    a=2*math.pi*i/NP; x,y=A*math.cos(a),A*math.sin(a); col=COL_A if i%2==0 else COL_B
    L=BOSS+GT+col+POST_H+3.9
    adds+=[cyl("b%d"%i,4.8,BOSS+0.3,PLATE_T-0.3,x,y,32),cyl("p%d"%i,PIN/2,L+0.3,PLATE_T-0.3,x,y,28)]
boolean(pl,adds,'UNION'); parts["Hub_Plate"]=pl
HC_H=ZPL-PLATE_T
SPIG=6.0
hc=extrude("Head_Cup",[circle(R,128),circle(R-WALL,128)],HC_H-3,3)
fl=extrude("hf",[circle(R,128),circle(SPIG+0.25,48),circle(4.0,24,0,-30)],3.3,0)
sl=extrude("hs",[circle(SPIG+3.5,48),circle(SPIG+0.25,48)],8.3,2.7)
po=[box("s1",4.5,14,TAB_Z-3+0.3,2.7,SBC-TABH/2,0),box("s2",4.5,14,TAB_Z-3+0.3,2.7,SBC+TABH/2,0)]
pg=[cyl("pg%d"%k,1.3,4.3,HC_H-0.3,PEG_R*math.cos(a),PEG_R*math.sin(a),20) for k,a in enumerate(PEGA)]
boolean(hc,[fl,sl]+po+pg,'UNION')
boolean(hc,[cyl("h1",0.9,9,TAB_Z-8,SBC-TABH/2,0,16),cyl("h2",0.9,9,TAB_Z-8,SBC+TABH/2,0,16)],'DIFFERENCE'); parts["Head_Cup"]=hc
CAP_TOP=ZPL+BOSS+GT+COL_B+POST_H+CAP_GAP+5.2
SUNF=ZPL+BOSS+GT
POST_L=CAP_TOP+1.0-(SUNF+0.2)
post=cyl("Disk_Post",5.0,POST_L,0,seg=40); boolean(post,[cyl("pp",2.95,4.3,-4.0,seg=24)],'UNION'); parts["Disk_Post"]=post
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=72,v_segments=36,radius=34,matrix=Matrix.Diagonal((1,1,0.30,1)))
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if not e.is_manifold])
ga=math.pi*(3-math.sqrt(5))
for i in range(1,150):          # phyllotaxis florets
    r=2.6*math.sqrt(i); 
    if r>31: break
    a=i*ga; x,y=r*math.cos(a),r*math.sin(a); z=10.2*math.sqrt(max(0,1-(r/34)**2))
    bmesh.ops.create_uvsphere(bm,u_segments=10,v_segments=6,radius=1.7-0.6*r/31,matrix=Matrix.Translation((x,y,z-0.4)))
disk=mesh_obj("Floret_Disk",bm)
me=D.meshes.new_from_object(disk); 
parts["Floret_Disk"]=disk
FANS=[[[[7.8,7.8],[9.6,5.8],[10.1,5.8],[18.3,9.3],[22.0,10.5],[25.8,11.5],[54.9,16.7],[60.3,17.5],[65.7,18.0],[69.8,14.4],[66.6,10.1],[51.6,7.9],[44.9,6.7],[42.3,6.1],[42.0,5.6],[42.0,5.0],[42.7,4.6],[56.2,3.8],[79.0,3.0],[79.3,1.6],[79.7,1.2],[80.2,1.1],[81.4,1.5],[80.2,-1.5],[81.1,-4.6],[79.9,-4.1],[79.4,-4.1],[79.0,-4.5],[78.5,-5.8],[65.9,-5.1],[57.7,-4.9],[44.2,-5.1],[43.5,-5.5],[43.5,-6.1],[44.0,-6.6],[51.9,-8.7],[60.6,-10.7],[70.2,-12.3],[72.9,-16.6],[68.9,-19.8],[41.4,-15.0],[29.4,-12.4],[24.6,-11.2],[19.9,-9.7],[10.0,-5.8],[9.3,-5.9],[7.4,-8.2],[5.2,-9.7],[2.9,-10.6],[0.3,-11.0],[-2.4,-10.7],[-5.2,-9.7],[-7.4,-8.2],[-9.2,-6.1],[-10.2,-4.2],[-10.8,-2.1],[-11.0,0.0],[-10.8,2.1],[-10.2,4.2],[-9.1,6.1],[-7.8,7.8],[-6.1,9.2],[-4.2,10.2],[-2.1,10.8],[0.0,11.0],[2.1,10.8],[4.2,10.2],[6.1,9.1]],[[30.7,9.6],[29.8,8.8],[29.7,7.6],[30.3,6.6],[30.8,6.4],[31.5,6.3],[47.6,9.6],[48.6,10.2],[48.9,11.3],[48.7,12.0],[48.3,12.5],[47.7,12.8],[47.0,12.9]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[7.8,7.8],[9.6,5.8],[10.1,5.8],[17.1,8.7],[24.3,11.1],[31.8,12.9],[39.3,14.4],[45.2,15.3],[52.0,16.1],[71.6,17.2],[72.1,16.2],[72.5,15.9],[73.0,15.9],[74.1,16.3],[73.2,13.9],[74.3,11.5],[73.1,11.8],[72.6,11.8],[72.2,11.4],[71.8,10.4],[64.4,10.0],[56.2,8.9],[44.6,6.7],[44.2,6.4],[44.1,5.8],[44.3,5.4],[44.8,5.2],[65.8,4.6],[69.0,1.2],[65.9,-2.3],[50.0,-3.4],[49.4,-3.8],[49.4,-4.5],[50.0,-5.0],[74.1,-7.7],[77.6,-11.7],[73.9,-15.5],[66.0,-15.6],[59.0,-15.4],[46.8,-14.1],[26.1,-10.8],[18.5,-8.8],[10.0,-5.7],[9.3,-5.9],[8.2,-7.4],[7.0,-8.5],[4.7,-9.9],[1.6,-10.9],[-1.4,-10.9],[-3.7,-10.4],[-5.9,-9.3],[-7.8,-7.8],[-9.2,-6.1],[-10.2,-4.2],[-10.8,-2.1],[-11.0,0.0],[-10.8,2.1],[-10.2,4.2],[-9.1,6.1],[-7.8,7.8],[-6.1,9.2],[-4.2,10.2],[-2.1,10.8],[0.0,11.0],[2.1,10.8],[4.2,10.2],[6.1,9.1]],[[34.5,-5.2],[33.7,-5.5],[33.1,-5.9],[32.7,-6.5],[32.5,-7.2],[32.6,-8.0],[32.9,-8.7],[33.4,-9.2],[34.1,-9.5],[52.4,-12.2],[53.1,-12.1],[53.8,-11.8],[54.3,-11.3],[54.6,-10.6],[54.7,-9.7],[54.4,-8.9],[53.9,-8.3],[53.1,-7.9]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[9.4,-6.0],[7.6,-8.0],[5.9,-9.3],[4.0,-10.3],[1.9,-10.8],[-0.3,-11.0],[-2.4,-10.7],[-4.5,-10.1],[-6.3,-9.0],[-8.0,-7.6],[-9.3,-5.9],[-10.3,-4.0],[-10.8,-1.9],[-11.0,0.3],[-10.7,2.4],[-10.1,4.5],[-9.0,6.3],[-7.2,8.3],[-5.0,9.8],[-2.4,10.7],[0.3,11.0],[2.9,10.6],[5.2,9.7],[7.4,8.2],[9.4,5.8],[10.1,5.6],[16.5,8.3],[22.6,10.3],[37.9,14.1],[55.4,18.9],[66.1,21.6],[70.4,19.0],[68.2,14.5],[57.7,10.8],[44.3,7.1],[43.8,6.6],[43.9,5.9],[44.6,5.5],[55.1,5.9],[79.9,8.0],[84.5,4.0],[81.0,-1.0],[69.8,-2.4],[36.6,-4.8],[36.0,-5.2],[35.9,-5.9],[36.4,-6.4],[62.4,-16.0],[62.3,-17.3],[62.5,-17.8],[63.0,-18.1],[64.2,-18.1],[62.3,-20.3],[62.1,-23.3],[61.3,-22.5],[60.7,-22.4],[60.2,-22.6],[59.4,-23.5],[45.4,-18.1],[39.2,-16.2],[22.7,-11.5],[16.6,-9.2],[9.9,-6.0]],[[37.2,2.5],[36.5,2.2],[35.9,1.7],[35.6,0.9],[35.5,0.1],[35.8,-0.6],[36.2,-1.2],[36.8,-1.6],[37.6,-1.8],[57.6,-0.9],[58.3,-0.7],[58.9,-0.2],[59.3,0.4],[59.5,1.2],[59.4,2.0],[59.0,2.8],[58.3,3.3],[57.4,3.5]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[9.2,6.0],[9.6,5.8],[10.1,5.8],[15.9,8.3],[21.3,10.1],[25.4,11.1],[31.1,12.1],[42.5,13.4],[54.6,14.1],[61.1,14.3],[61.5,13.3],[61.9,12.9],[62.4,12.8],[63.5,13.2],[62.5,10.7],[63.4,8.2],[62.3,8.6],[61.8,8.6],[61.4,8.2],[60.9,7.2],[52.1,7.2],[44.6,6.5],[44.0,6.0],[44.0,5.3],[44.6,4.9],[53.0,4.0],[71.8,1.2],[74.6,-3.1],[70.6,-6.4],[61.9,-5.1],[52.2,-4.5],[43.4,-4.3],[42.7,-4.8],[42.7,-5.5],[43.2,-5.9],[75.6,-13.9],[78.0,-17.9],[74.3,-20.7],[54.1,-17.3],[43.7,-15.2],[25.5,-10.9],[17.9,-8.6],[10.0,-5.5],[9.4,-5.8],[8.3,-7.2],[7.0,-8.5],[4.7,-9.9],[1.6,-10.9],[-1.4,-10.9],[-3.7,-10.4],[-5.9,-9.3],[-7.8,-7.8],[-9.2,-6.1],[-10.2,-4.2],[-10.8,-2.1],[-11.0,0.0],[-10.8,2.1],[-10.2,4.2],[-9.1,6.1],[-7.8,7.8],[-6.1,9.2],[-4.2,10.2],[-2.1,10.8],[0.0,11.0],[2.1,10.8],[4.2,10.2],[6.1,9.1],[7.8,7.8]],[[33.5,2.7],[32.8,2.5],[32.3,2.0],[31.9,1.3],[31.8,0.6],[31.9,-0.1],[32.3,-0.8],[32.8,-1.2],[33.5,-1.5],[51.1,-2.3],[51.8,-2.2],[52.4,-1.8],[52.8,-1.2],[53.1,-0.5],[53.1,0.3],[52.7,1.1],[52.1,1.6],[51.3,1.9]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[9.9,-6.1],[9.1,-6.2],[7.6,-8.0],[5.9,-9.3],[4.2,-10.2],[2.4,-10.7],[0.3,-11.0],[-1.9,-10.8],[-4.0,-10.3],[-5.7,-9.4],[-7.4,-8.2],[-8.8,-6.5],[-9.9,-4.7],[-10.7,-2.7],[-11.0,-0.5],[-10.9,1.6],[-10.4,3.7],[-9.4,5.7],[-8.0,7.6],[-6.1,9.2],[-3.7,10.4],[-1.4,10.9],[1.6,10.9],[4.5,10.1],[6.8,8.7],[8.2,7.4],[9.2,6.0],[9.9,5.8],[17.9,9.0],[24.4,11.0],[43.3,15.3],[52.5,17.1],[60.0,18.1],[71.0,19.3],[74.5,16.4],[71.9,12.5],[40.9,5.8],[40.5,5.6],[40.3,5.2],[40.5,4.5],[41.1,4.2],[61.3,4.2],[75.1,3.7],[75.6,2.5],[75.9,2.2],[76.4,2.2],[77.6,2.6],[76.6,0.0],[77.6,-2.6],[76.4,-2.2],[75.9,-2.2],[75.5,-2.6],[75.1,-3.7],[62.1,-4.2],[46.8,-4.2],[46.4,-4.3],[46.1,-4.7],[46.0,-5.2],[46.3,-5.6],[47.6,-5.9],[54.5,-6.7],[68.4,-7.7],[72.2,-12.0],[68.3,-16.3],[61.8,-16.3],[54.5,-15.8],[39.2,-13.9],[28.0,-12.2],[23.3,-11.2],[19.4,-10.1],[14.9,-8.3]],[[32.0,-5.9],[31.3,-6.1],[30.7,-6.5],[30.1,-7.8],[30.5,-9.1],[30.9,-9.6],[31.6,-9.9],[48.4,-12.6],[49.8,-12.3],[50.5,-11.1],[50.6,-10.3],[50.4,-9.6],[49.9,-9.0],[49.1,-8.6]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[8.9,6.5],[9.3,6.2],[9.8,6.3],[14.9,8.8],[19.5,10.7],[24.2,12.2],[28.2,13.2],[37.1,15.1],[56.7,18.6],[63.3,19.6],[69.0,20.1],[73.2,16.3],[69.9,11.8],[57.2,10.1],[49.3,8.8],[43.3,7.4],[42.9,7.0],[42.9,6.3],[43.6,5.9],[79.0,4.3],[82.6,-0.3],[78.4,-4.4],[68.6,-3.8],[61.4,-3.5],[50.3,-3.6],[49.7,-4.0],[49.6,-4.7],[50.1,-5.2],[57.9,-6.3],[65.2,-6.8],[65.6,-7.8],[66.0,-8.2],[66.4,-8.3],[67.6,-8.0],[66.5,-10.4],[67.3,-12.9],[66.2,-12.4],[65.7,-12.4],[65.3,-12.8],[64.8,-13.8],[42.2,-12.1],[31.7,-10.7],[25.1,-9.6],[20.7,-8.6],[15.6,-7.0],[10.2,-5.2],[9.6,-5.4],[8.5,-7.0],[7.2,-8.3],[5.0,-9.8],[2.1,-10.8],[-1.1,-10.9],[-3.2,-10.5],[-5.4,-9.6],[-7.4,-8.2],[-8.8,-6.5],[-9.9,-4.7],[-10.7,-2.7],[-11.0,-0.5],[-10.9,1.6],[-10.4,3.7],[-9.4,5.7],[-8.2,7.4],[-6.5,8.8],[-4.7,9.9],[-2.7,10.7],[-0.5,11.0],[1.6,10.9],[3.7,10.4],[5.7,9.4],[7.4,8.2]],[[31.8,11.1],[30.9,10.2],[30.7,8.9],[31.4,7.9],[32.1,7.5],[32.8,7.5],[49.8,11.2],[50.9,12.0],[51.2,13.2],[51.0,13.9],[50.5,14.5],[49.9,14.9],[49.1,14.9]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[10.0,-6.0],[9.2,-6.1],[7.6,-8.0],[5.9,-9.3],[4.2,-10.2],[2.4,-10.7],[0.3,-11.0],[-1.9,-10.8],[-4.0,-10.3],[-5.7,-9.4],[-7.4,-8.2],[-8.8,-6.5],[-9.9,-4.7],[-10.7,-2.7],[-11.0,-0.5],[-10.9,1.6],[-10.4,3.7],[-9.4,5.7],[-8.0,7.6],[-6.1,9.2],[-4.0,10.3],[-1.6,10.9],[1.4,10.9],[4.5,10.1],[6.8,8.7],[8.2,7.4],[9.2,6.0],[9.9,5.8],[16.9,8.6],[23.7,10.8],[28.9,12.2],[41.9,15.1],[51.6,16.8],[74.5,20.3],[75.1,19.3],[75.5,18.9],[76.1,19.0],[77.1,19.6],[76.6,16.7],[78.0,14.2],[76.8,14.4],[76.3,14.2],[76.0,13.8],[75.8,12.6],[63.7,10.2],[55.1,8.1],[54.6,7.7],[54.7,6.9],[55.3,6.5],[66.9,7.7],[70.5,4.8],[68.1,0.9],[52.8,-2.1],[45.0,-3.1],[34.6,-3.8],[34.2,-4.0],[34.0,-4.4],[34.0,-5.0],[34.5,-5.4],[57.9,-12.2],[71.4,-16.7],[73.5,-21.1],[69.4,-23.7],[55.5,-20.4],[37.8,-15.3],[24.0,-11.6],[17.7,-9.4]],[[31.8,2.3],[30.8,1.6],[30.5,0.9],[30.5,0.2],[31.1,-0.9],[32.3,-1.4],[48.7,-0.2],[49.9,0.4],[50.4,1.6],[50.3,2.3],[49.9,2.9],[49.3,3.4],[48.5,3.6]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[9.2,6.0],[9.7,5.7],[10.1,5.8],[17.3,8.8],[23.7,10.8],[36.8,13.7],[52.8,17.6],[63.2,19.4],[67.1,16.6],[64.7,12.4],[56.1,10.1],[38.6,6.0],[38.0,5.5],[38.0,4.9],[38.3,4.6],[38.7,4.4],[63.5,2.6],[73.7,1.4],[73.9,0.1],[74.3,-0.3],[74.8,-0.4],[76.0,-0.2],[74.6,-2.8],[75.2,-5.8],[74.2,-5.2],[73.6,-5.2],[73.2,-5.5],[72.6,-6.6],[57.8,-5.0],[50.3,-4.5],[45.2,-4.3],[44.6,-4.6],[44.4,-5.1],[44.6,-5.6],[45.0,-5.8],[52.9,-7.6],[60.0,-8.8],[70.4,-10.1],[73.7,-14.8],[69.4,-18.5],[38.5,-13.7],[27.1,-11.6],[23.1,-10.6],[19.2,-9.4],[9.9,-5.7],[9.3,-5.9],[8.2,-7.4],[6.8,-8.7],[4.5,-10.1],[1.6,-10.9],[-1.6,-10.9],[-4.0,-10.3],[-5.9,-9.3],[-7.8,-7.8],[-9.2,-6.1],[-10.2,-4.2],[-10.8,-2.1],[-11.0,0.0],[-10.8,2.1],[-10.2,4.2],[-9.1,6.1],[-7.8,7.8],[-6.1,9.2],[-4.2,10.2],[-2.1,10.8],[0.0,11.0],[2.1,10.8],[4.2,10.2],[6.1,9.1],[7.8,7.8]],[[32.9,-5.9],[31.7,-6.4],[31.0,-7.5],[31.0,-8.2],[31.2,-8.8],[31.7,-9.4],[32.4,-9.8],[49.5,-13.2],[50.8,-12.9],[51.3,-12.4],[51.6,-11.8],[51.8,-11.1],[51.5,-10.3],[51.0,-9.7],[50.4,-9.3]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]]]
for k,lp in enumerate(FANS):
    holes=[h for h in lp[1:] if max(abs(x) for x,y in h)>6.5 or max(abs(y) for x,y in h)>6.5]   # drop the square hole
    root=extrude("Daisy_Petal_%d"%(k+1),[[tuple(p) for p in lp[0]]]+[[tuple(p) for p in h] for h in holes],3.0)
    boolean(root,[cyl("bb%d"%k,10.4,ROOT_T-2.7,2.7,seg=60)],'UNION')
    boolean(root,[box("sq%d"%k,POSTS+0.4,POSTS+0.4,ROOT_T+2,-1)],'DIFFERENCE')
    parts["Daisy_Petal_%d"%(k+1)]=root
PR=6.05*K
bc=extrude("Base_Cup",[circle(PR+3.0,128),circle(PR-2.5,128)],30-3,3)
boolean(bc,[cyl("bf",PR+3.0,3.3,0,seg=128),extrude("lip",[circle(PR+3.0,128),circle(PR+0.4,128)],3.0,30)],'UNION')
boolean(bc,[box("usb",14,10,10,-1,0,PR+1),box("wire",8,8,6,29,0,PR+1)],'DIFFERENCE'); parts["Base_Cup"]=bc
def check(o):
    bm=bmesh.new(); bm.from_mesh(o.data); nm=sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    d=o.dimensions; return dict(nm=nm,mm=[round(d.x),round(d.y),round(d.z)])
report={k:check(o) for k,o in parts.items()}
def place(src,mat,name):
    o=D.objects.new(name,src.data); o.matrix_world=mat; AS.objects.link(o); return o
place(parts["Base_Cup"],Matrix.Translation((0,0,-30)),"a_basecup")
for n in ("Plant_1_Base","Plant_2_Middle","Plant_3_Top","Mouth_L","Mouth_R","Mouth_S","Frond_L","Frond_R"):
    place(parts[n],Matrix(),"a_"+n)
zx=Vector((1,0,0)); zz=HN.normalized(); zy=zz.cross(zx).normalized()
Hrot=Matrix(((zx.x,zy.x,zz.x,0),(zx.y,zy.y,zz.y,0),(zx.z,zy.z,zz.z,0),(0,0,0,1)))
H=Matrix.Translation(NECK_END*K)@Hrot
place(parts["Head_Cup"],H,"a_cup"); place(parts["Hub_Plate"],H@Matrix.Translation((0,0,ZPL-PLATE_T)),"a_plate")
place(parts["Sun_Gear"],H@Matrix.Translation((0,0,ZPL+BOSS)),"a_sun")
place(parts["Disk_Post"],H@Matrix.Translation((0,0,SUNF+0.2)),"a_post")
place(parts["Floret_Disk"],H@Matrix.Translation((0,0,SUNF+0.2+POST_L)),"a_disk")
PETALS=[]
for i in range(NP):
    a=2*math.pi*i/NP; c,s=math.cos(a),math.sin(a); col=COL_A if i%2==0 else COL_B
    place(parts["Planet_A_x4" if i%2==0 else "Planet_B_x4"],H@Matrix.Translation((A*c,A*s,ZPL+BOSS))@Matrix.Rotation(a,4,'Z'),"a_planet%d"%i)
    zr=ZPL+BOSS+GT+col
    Mp=Matrix.Translation((A*c,A*s,zr))@Matrix.Rotation(a+math.radians(12*(1 if i%2 else -1)),4,'Z')
    po=place(parts["Daisy_Petal_%d"%(i+1)],H@Mp,"a_petal%d"%i)
    place(parts["Cap_x8"],H@Matrix.Translation((A*c,A*s,ZPL+BOSS+GT+col+POST_H+CAP_GAP)),"a_cap%d"%i)
    PETALS.append((po,H,Mp,Vector((A*c,A*s,0)),i%2))

tmp=bpy.data.collections.get('_kit_tmp')
for o in list(tmp.objects):
    me=o.data; bpy.data.objects.remove(o,do_unlink=True)
    if me and me.users==0: bpy.data.meshes.remove(me)
bpy.data.collections.remove(tmp)
os.makedirs(EXPORT_DIR,exist_ok=True)
for k,o in parts.items():
    for x in bpy.context.view_layer.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.wm.stl_export(filepath=os.path.join(EXPORT_DIR,k+".stl"),export_selected_objects=True,global_scale=1.0,use_scene_unit=False)
def _lc(lc):
    yield lc
    for ch in lc.children: yield from _lc(ch)
for lc in _lc(bpy.context.view_layer.layer_collection):
    if lc.name=="Scene Collection": continue
    lc.hide_viewport = lc.name!="Mutant Kit (assembled)"
from mathutils import Euler
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp_=a.spaces.active; sp_.clip_start=0.5; sp_.clip_end=20000; sp_.shading.type='SOLID'; r3=sp_.region_3d
        r3.view_rotation=Euler((1.35,0,-0.4)).to_quaternion(); r3.view_location=Vector((0,-20,150)); r3.view_distance=800
result={"bad":{k:v for k,v in report.items() if v["nm"] or max(v["mm"])>100},"n":len(parts),"files":len(os.listdir(EXPORT_DIR))}
