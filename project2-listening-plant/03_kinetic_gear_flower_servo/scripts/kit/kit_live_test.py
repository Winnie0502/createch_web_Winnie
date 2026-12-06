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
# design unit: 1 = 1/6 cm of print (export scale 6 -> mm). Min wall 0.33, min tube r 0.25, spike root r 0.17.

# ---------- materials (art look = what the projection will paint on the white print) ----------
def P(m): return m.node_tree.nodes["Principled BSDF"]
def mat(name,c,rough=0.5,emit=0.0,ec=None,sss=0.0,trans=0.0,coat=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=P(m)
    p.inputs["Base Color"].default_value=(*c,1); p.inputs["Roughness"].default_value=rough
    if sss: p.inputs["Subsurface Weight"].default_value=sss; p.inputs["Subsurface Radius"].default_value=(0.6,0.25,0.2)
    if trans: p.inputs["Transmission Weight"].default_value=trans
    if coat: p.inputs["Coat Weight"].default_value=coat
    if emit: p.inputs["Emission Color"].default_value=(*(ec or c),1); p.inputs["Emission Strength"].default_value=emit
    return m
M_PORC=mat("Porcelain",(0.93,0.90,0.85),rough=0.22,sss=0.25,coat=0.5)
M_PINK=mat("PinkPorcelain",(0.88,0.56,0.56),rough=0.28,sss=0.3,coat=0.35)
M_RG=mat("RedGlass",(0.98,0.10,0.12),rough=0.05,trans=1.0,emit=0.45,ec=(1.0,0.06,0.08))
M_BLOOD=mat("PollutedLiquid",(0.30,0.0,0.015),rough=0.05,coat=1.0)
M_PUPIL=mat("Pupil",(1.0,0.05,0.07),rough=0.05,emit=2.5,ec=(1.0,0.05,0.06))
M_DIMPLE=mat("Dimple",(0.62,0.08,0.10),rough=0.3,sss=0.4)
def floret_mat(name,c1,c2,emit):
    m=mat(name,c1,rough=0.45,coat=0.4); nt=m.node_tree; p=P(m)
    tc=nt.nodes.new("ShaderNodeTexCoord"); vo=nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value=3.0
    nt.links.new(tc.outputs["Object"],vo.inputs["Vector"])
    cr=nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color=(*c2,1); cr.color_ramp.elements[1].color=(*c1,1)
    nt.links.new(vo.outputs["Distance"],cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"],p.inputs["Base Color"])
    nt.links.new(cr.outputs["Color"],p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value=emit
    return m
M_FLOR=floret_mat("FusedFlorets",(0.90,0.25,0.08),(0.25,0.01,0.02),0.35)
M_SUN=floret_mat("SunDisk",(0.45,0.06,0.05),(0.08,0.0,0.01),0.1)

H=Vector((0,-0.9,33.0)); HN=Vector((0,-1.25,1)).normalized()
def vein_mat(name):
    m=mat(name,(0.93,0.90,0.85),rough=0.22,sss=0.25,coat=0.5); nt=m.node_tree; p=P(m)
    tc=nt.nodes.new("ShaderNodeTexCoord")
    sub=nt.nodes.new("ShaderNodeVectorMath"); sub.operation='SUBTRACT'; sub.inputs[1].default_value=H
    nt.links.new(tc.outputs["Object"],sub.inputs[0])
    ln=nt.nodes.new("ShaderNodeVectorMath"); ln.operation='LENGTH'; nt.links.new(sub.outputs[0],ln.inputs[0])
    nz=nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=0.9; nz.inputs["Detail"].default_value=10; nt.links.new(tc.outputs["Object"],nz.inputs["Vector"])
    add=nt.nodes.new("ShaderNodeMath"); add.operation='MULTIPLY_ADD'; add.inputs[1].default_value=2.6
    nt.links.new(nz.outputs["Fac"],add.inputs[0]); nt.links.new(ln.outputs["Value"],add.inputs[2])
    mr=nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value=2.4; mr.inputs["From Max"].default_value=6.5
    nt.links.new(add.outputs[0],mr.inputs["Value"])
    inv=nt.nodes.new("ShaderNodeMath"); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1.0; inv.use_clamp=True; nt.links.new(mr.outputs["Result"],inv.inputs[1])
    mc=nt.nodes.new("ShaderNodeMix"); mc.data_type='RGBA'; mc.inputs["A"].default_value=(0.93,0.90,0.85,1); mc.inputs["B"].default_value=(0.55,0.02,0.04,1)
    nt.links.new(inv.outputs[0],mc.inputs["Factor"]); nt.links.new(mc.outputs["Result"],p.inputs["Base Color"])
    return m
M_PET=vein_mat("PetalVeins")
M_PLA=mat("WhitePLA",(0.86,0.86,0.84),rough=0.6)

# ---------- helpers ----------
OBJS=[]
def mk(name,bm,m,subd=1,solid=0.0,offset=0.0,smooth=True):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if isinstance(m,(list,tuple)):
        for mm in m: me.materials.append(mm)
    else: me.materials.append(m)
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

# ---------- BASE: milk-crown splash of polluted water (tendrils rise upward = self-supporting) ----------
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

# ---------- STEM: tapering pearl column with two large eyes ----------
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

# ---------- VEINS: thin tubes carrying polluted water, wrapping and touching the stem ----------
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

# ---------- MOUTHS: slender flytraps with fine (but >=2 mm) cilia ----------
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

# ---------- FRONDS: flat serrated blades sweeping UP (teeth are in the blade plane) ----------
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

# Stage 1: rebuild the mutant plant (final edited version), then cut it into a printable kit.
# Works in design units; K converts to mm at the end.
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

# ---------- edits made later in the user's Blender ----------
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
# base: wide splash, scaled so the whole base fits a 100 mm bed at K
BF = 0.63
for n in ("Base_Pad", "Base_Puddle", "Base_Crown"):
    obj(n).matrix_world = Matrix.Diagonal((1.5 * BF, 1.5 * BF, 1.2, 1)) @ obj(n).matrix_world
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=128, radius1=9.6 * BF, radius2=9.1 * BF, depth=1.1, matrix=Matrix.Translation((0, 0, 0.35)))
mk("Base_Plate", bm, M_BLOOD, subd=0)
# tongues inside the flytrap mouths
dg = bpy.context.evaluated_depsgraph_get()
for k in ("L", "R", "S"):
    lobe = obj("Mouth_" + k); eo = lobe.evaluated_get(dg); me = eo.to_mesh()
    pts = [lobe.matrix_world @ v.co for v in me.vertices]; eo.to_mesh_clear()
    c = sum(pts, Vector()) / len(pts); bm = bmesh.new()
    for p in pts: bm.verts.new(c + (p - c) * 0.8)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    mk("Mouth_%s_Tongue" % k, bm, M_PORC, subd=0)

# ---------- new neck: from the top pearl to the gear head (axis HN) ----------
top = sp(1.0)
NECK_END = top + Vector((0, 0, 1.0)) + HN * 2.4
neck_path = catmull([top - Vector((0, 0, 1.5)), top, top + Vector((0, 0, 1.0)), NECK_END], 24)
bm, _ = tube_bm(neck_path, lambda t: (1.05, 1.05), nring=20)
mk("New_Neck", bm, M_PORC, subd=0)
SPIGOT_R = 6.0 / K; SPIGOT_L = 10.0 / K       # plugs into the head cup

# ---------- helpers: evaluated mesh of a set of objects -> one bmesh ----------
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

# ---------- mouths and fronds become separate parts joined with a pin ----------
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

# ---------- stem + base, sliced into three pieces at pearl centres ----------
allb = gather(STEM_SET + ["Base_Pad", "Base_Puddle", "Base_Crown", "Base_Plate"])
for s in stubs:
    me = D.meshes.new("s"); s.to_mesh(me); allb.from_mesh(me); D.meshes.remove(me)
# spigot on the neck end (plugs into the head cup)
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


# Stage 2: gear daisy head + pins + base cup, all in mm. Needs stage 1 globals (PARTS, K, JOINTS, CUTS, NECK_END, HN ...)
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
# ---------- plant parts: scale to mm, drill pin holes ----------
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
# stem slices: 2 filament pins per cut
for (c,r),(lo,hi) in zip(CUTS,(("Plant_1_Base","Plant_2_Middle"),("Plant_2_Middle","Plant_3_Top"))):
    off=min(0.42*r*K,5.0)
    for s in (-1,1):
        cp=Vector((c.x*K+s*off,c.y*K,c.z*K))
        for n in (lo,hi): boolean(P[n],[pin("ph",cp,Vector((0,0,1)))],'DIFFERENCE')
# mouths / fronds: one pin along the stalk direction
host={}
for n,(p,d) in JOINTS.items():
    z=p.z
    host[n]="Plant_1_Base" if z<CUTS[0][0].z else ("Plant_2_Middle" if z<CUTS[1][0].z else "Plant_3_Top")
    for m in (n,host[n]): boolean(P[m],[pin("ph",p*K,d,7.0)],'DIFFERENCE')
for n in P: parts[n]=P[n]
# ---------- the gear daisy head (same mechanism as before, daisy petals) ----------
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
# daisy centre: a domed disc of florets, on a post from the sun gear (turns the other way)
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
FANS=[[[[9.17,6.08],[9.57,5.82],[10.05,5.84],[14.71,7.91],[18.34,9.33],[22.04,10.52],[25.8,11.46],[32.67,12.77],[54.9,16.66],[60.3,17.46],[65.73,18.0],[69.76,14.43],[66.62,10.05],[51.62,7.89],[44.89,6.69],[42.33,6.11],[42.09,5.9],[41.95,5.62],[41.93,5.31],[42.03,5.01],[42.31,4.73],[42.68,4.61],[56.17,3.81],[63.46,3.48],[78.96,2.98],[79.34,1.64],[79.68,1.23],[80.2,1.13],[81.39,1.54],[80.25,-1.52],[81.08,-4.61],[79.94,-4.09],[79.41,-4.14],[79.03,-4.51],[78.52,-5.8],[65.87,-5.12],[57.73,-4.91],[44.24,-5.06],[43.86,-5.16],[43.54,-5.5],[43.46,-5.8],[43.5,-6.12],[43.71,-6.44],[43.98,-6.61],[51.91,-8.69],[60.59,-10.68],[65.36,-11.54],[70.16,-12.27],[72.92,-16.56],[68.94,-19.76],[58.43,-17.82],[41.4,-14.99],[35.76,-13.86],[29.35,-12.41],[24.58,-11.2],[19.89,-9.72],[15.26,-7.99],[9.99,-5.76],[9.67,-5.76],[9.31,-5.92],[8.33,-7.19],[7.39,-8.15],[6.34,-8.99],[5.19,-9.7],[4.2,-10.16],[2.93,-10.6],[1.61,-10.88],[0.27,-11.0],[-1.08,-10.95],[-2.41,-10.73],[-3.95,-10.26],[-5.18,-9.7],[-6.33,-9.0],[-7.38,-8.15],[-8.33,-7.18],[-9.15,-6.11],[-10.16,-4.2],[-10.79,-2.14],[-11.0,0.0],[-10.79,2.15],[-10.16,4.21],[-9.14,6.12],[-7.77,7.78],[-6.11,9.15],[-4.2,10.16],[-2.14,10.79],[0.0,11.0],[2.15,10.79],[4.21,10.16],[6.12,9.14],[7.78,7.77]],[[30.66,9.56],[30.17,9.23],[29.83,8.76],[29.66,8.19],[29.69,7.61],[29.92,7.07],[30.31,6.64],[30.83,6.36],[31.5,6.29],[47.64,9.57],[48.16,9.82],[48.58,10.24],[48.83,10.77],[48.88,11.35],[48.7,12.0],[48.28,12.52],[47.7,12.85],[47.04,12.92]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[9.19,6.06],[9.58,5.81],[10.05,5.82],[13.9,7.48],[17.06,8.73],[21.07,10.14],[24.33,11.12],[27.62,11.98],[31.77,12.91],[39.29,14.41],[45.19,15.33],[51.99,16.06],[58.81,16.55],[71.61,17.25],[72.07,16.25],[72.49,15.9],[72.96,15.88],[74.13,16.29],[73.25,13.86],[74.28,11.48],[73.07,11.82],[72.61,11.77],[72.22,11.4],[71.81,10.37],[67.7,10.23],[64.41,9.99],[60.33,9.53],[56.25,8.92],[44.64,6.74],[44.21,6.41],[44.09,6.13],[44.09,5.81],[44.31,5.4],[44.79,5.17],[50.15,5.09],[60.59,4.7],[65.81,4.6],[68.98,1.2],[65.93,-2.3],[60.72,-2.58],[49.98,-3.36],[49.62,-3.52],[49.37,-3.82],[49.3,-4.13],[49.39,-4.51],[49.64,-4.81],[50.0,-4.95],[67.39,-7.0],[74.14,-7.68],[77.57,-11.7],[73.93,-15.53],[66.03,-15.61],[59.01,-15.36],[52.89,-14.83],[46.8,-14.07],[32.1,-11.86],[26.08,-10.84],[22.67,-10.06],[18.48,-8.85],[15.18,-7.7],[9.97,-5.65],[9.58,-5.7],[9.31,-5.88],[8.15,-7.38],[6.97,-8.51],[5.88,-9.3],[4.7,-9.95],[3.19,-10.53],[1.62,-10.88],[0.27,-11.0],[-1.35,-10.92],[-2.41,-10.73],[-3.7,-10.36],[-4.71,-9.94],[-5.88,-9.3],[-6.77,-8.67],[-7.77,-7.78],[-9.15,-6.11],[-10.16,-4.2],[-10.79,-2.14],[-11.0,0.0],[-10.79,2.15],[-10.16,4.21],[-9.14,6.12],[-7.77,7.78],[-6.11,9.15],[-4.2,10.16],[-2.14,10.79],[0.0,11.0],[2.15,10.79],[4.21,10.16],[6.12,9.14],[7.78,7.77]],[[34.51,-5.23],[33.69,-5.45],[33.07,-5.91],[32.67,-6.5],[32.49,-7.25],[32.56,-7.96],[32.89,-8.66],[33.4,-9.16],[34.09,-9.49],[52.41,-12.19],[53.12,-12.12],[53.82,-11.79],[54.32,-11.28],[54.65,-10.59],[54.71,-9.74],[54.44,-8.94],[53.88,-8.31],[53.12,-7.93]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[8.99,-6.33],[7.59,-7.96],[5.89,-9.29],[3.96,-10.26],[1.89,-10.84],[-0.27,-11.0],[-2.41,-10.73],[-4.45,-10.06],[-6.33,-9.0],[-7.96,-7.59],[-9.29,-5.89],[-10.26,-3.96],[-10.84,-1.89],[-11.0,0.27],[-10.73,2.41],[-10.06,4.45],[-9.0,6.33],[-8.15,7.38],[-7.19,8.33],[-6.12,9.14],[-4.95,9.82],[-3.71,10.36],[-2.41,10.73],[-1.08,10.95],[0.27,11.0],[1.61,10.88],[2.93,10.6],[3.96,10.26],[5.19,9.7],[6.34,8.99],[7.39,8.15],[8.33,7.18],[9.39,5.81],[9.67,5.66],[10.07,5.64],[16.54,8.33],[19.54,9.4],[22.56,10.34],[25.61,11.14],[37.9,14.05],[55.37,18.92],[66.1,21.56],[70.37,18.98],[68.25,14.48],[63.01,12.57],[57.72,10.83],[52.38,9.26],[44.3,7.07],[43.98,6.84],[43.82,6.56],[43.8,6.17],[43.92,5.88],[44.21,5.61],[44.59,5.52],[49.59,5.62],[55.12,5.87],[61.57,6.33],[79.93,7.98],[84.52,3.96],[80.99,-1.03],[75.42,-1.82],[69.8,-2.42],[36.61,-4.82],[36.24,-4.94],[36.02,-5.15],[35.87,-5.5],[35.91,-5.89],[36.06,-6.15],[36.38,-6.37],[46.62,-10.29],[58.28,-14.47],[62.37,-16.04],[62.33,-17.32],[62.55,-17.82],[63.04,-18.06],[64.24,-18.09],[62.3,-20.32],[62.15,-23.34],[61.26,-22.53],[60.74,-22.37],[60.24,-22.58],[59.38,-23.54],[50.75,-20.09],[45.37,-18.12],[39.23,-16.17],[22.68,-11.49],[19.97,-10.54],[16.63,-9.2],[9.93,-6.05],[9.45,-6.02]],[[37.16,2.53],[36.45,2.19],[35.93,1.68],[35.57,0.89],[35.53,0.1],[35.75,-0.6],[36.22,-1.24],[36.82,-1.64],[37.59,-1.84],[57.57,-0.87],[58.27,-0.66],[58.9,-0.19],[59.31,0.42],[59.5,1.18],[59.39,2.04],[58.96,2.8],[58.27,3.33],[57.43,3.55]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[9.19,6.05],[9.64,5.76],[10.09,5.79],[15.9,8.29],[18.58,9.27],[21.3,10.12],[25.45,11.11],[31.07,12.14],[36.04,12.8],[42.46,13.38],[54.61,14.13],[61.07,14.33],[61.49,13.26],[61.89,12.89],[62.36,12.84],[63.55,13.2],[62.53,10.72],[63.44,8.2],[62.27,8.61],[61.8,8.58],[61.38,8.23],[60.92,7.18],[56.17,7.29],[52.09,7.2],[48.68,6.96],[44.62,6.46],[44.26,6.32],[44.02,6.02],[43.94,5.64],[44.04,5.28],[44.24,5.04],[44.59,4.89],[52.97,3.96],[71.85,1.23],[74.64,-3.14],[70.59,-6.38],[65.85,-5.6],[61.87,-5.13],[57.07,-4.75],[52.25,-4.54],[43.36,-4.34],[42.99,-4.47],[42.73,-4.75],[42.62,-5.12],[42.71,-5.5],[42.9,-5.75],[43.24,-5.92],[54.21,-8.53],[69.59,-12.5],[75.62,-13.87],[78.0,-17.87],[74.28,-20.67],[54.11,-17.28],[43.67,-15.15],[25.52,-10.9],[22.1,-9.93],[17.87,-8.55],[10.03,-5.55],[9.64,-5.61],[9.38,-5.78],[8.33,-7.19],[6.98,-8.5],[5.89,-9.29],[4.7,-9.95],[3.19,-10.53],[1.62,-10.88],[0.27,-11.0],[-1.35,-10.92],[-2.41,-10.73],[-3.7,-10.36],[-4.71,-9.94],[-5.88,-9.3],[-6.77,-8.67],[-7.77,-7.78],[-9.15,-6.11],[-10.16,-4.2],[-10.79,-2.14],[-11.0,0.0],[-10.79,2.15],[-10.16,4.21],[-9.14,6.12],[-7.77,7.78],[-6.11,9.15],[-4.2,10.16],[-2.14,10.79],[0.0,11.0],[2.15,10.79],[4.21,10.16],[6.12,9.14],[7.78,7.77]],[[33.53,2.73],[32.82,2.47],[32.28,2.02],[31.87,1.3],[31.76,0.55],[31.9,-0.14],[32.29,-0.78],[32.83,-1.23],[33.55,-1.48],[51.06,-2.3],[51.75,-2.16],[52.4,-1.77],[52.84,-1.22],[53.09,-0.51],[53.07,0.32],[52.72,1.08],[52.11,1.65],[51.33,1.94]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[9.9,-6.07],[9.51,-6.03],[9.14,-6.19],[7.59,-7.96],[5.88,-9.3],[4.2,-10.16],[2.41,-10.73],[0.27,-11.0],[-1.88,-10.84],[-3.95,-10.26],[-5.66,-9.43],[-7.39,-8.15],[-8.84,-6.55],[-9.95,-4.7],[-10.67,-2.67],[-10.99,-0.53],[-10.88,1.62],[-10.36,3.71],[-9.43,5.66],[-8.67,6.76],[-7.96,7.59],[-6.98,8.5],[-6.11,9.15],[-4.94,9.83],[-3.71,10.36],[-2.67,10.67],[-1.35,10.92],[0.0,11.0],[1.61,10.88],[2.94,10.6],[4.46,10.05],[5.66,9.43],[6.77,8.67],[8.15,7.39],[9.25,5.99],[9.52,5.81],[9.91,5.76],[14.73,7.79],[17.9,8.99],[21.1,10.06],[24.35,11.01],[27.63,11.81],[43.3,15.31],[52.45,17.07],[60.0,18.14],[70.95,19.33],[74.52,16.35],[71.93,12.48],[66.22,11.34],[54.06,8.62],[40.89,5.83],[40.49,5.6],[40.28,5.2],[40.3,4.81],[40.45,4.54],[40.68,4.34],[41.06,4.25],[61.29,4.24],[67.32,4.07],[75.06,3.66],[75.56,2.5],[75.93,2.2],[76.41,2.17],[77.58,2.56],[76.61,0.0],[77.58,-2.56],[76.41,-2.17],[75.93,-2.2],[75.52,-2.57],[75.08,-3.66],[68.19,-4.03],[62.15,-4.23],[46.81,-4.22],[46.37,-4.35],[46.07,-4.7],[46.03,-5.23],[46.28,-5.62],[46.62,-5.8],[47.58,-5.93],[54.51,-6.67],[68.37,-7.65],[72.2,-12.01],[68.27,-16.28],[61.77,-16.28],[54.48,-15.77],[48.84,-15.13],[39.22,-13.86],[28.04,-12.18],[23.31,-11.2],[19.44,-10.06],[14.91,-8.35]],[[32.05,-5.87],[31.28,-6.07],[30.69,-6.49],[30.31,-7.05],[30.12,-7.75],[30.18,-8.43],[30.48,-9.08],[30.95,-9.57],[31.6,-9.89],[48.41,-12.62],[49.09,-12.56],[49.75,-12.26],[50.23,-11.79],[50.55,-11.14],[50.62,-10.34],[50.37,-9.58],[49.85,-8.97],[49.14,-8.6]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[8.89,6.48],[9.3,6.24],[9.78,6.27],[14.92,8.75],[19.5,10.66],[24.2,12.24],[28.21,13.25],[37.12,15.09],[56.69,18.59],[63.26,19.58],[69.05,20.15],[73.24,16.32],[69.87,11.75],[57.17,10.12],[49.27,8.77],[43.33,7.41],[43.06,7.25],[42.87,7.0],[42.8,6.62],[42.88,6.31],[43.19,5.97],[43.57,5.86],[61.62,4.97],[79.01,4.27],[82.64,-0.33],[78.44,-4.42],[68.56,-3.76],[61.35,-3.5],[55.94,-3.5],[50.32,-3.62],[49.95,-3.73],[49.67,-4.0],[49.56,-4.29],[49.59,-4.68],[49.8,-5.01],[50.14,-5.19],[54.21,-5.82],[57.87,-6.26],[61.54,-6.56],[65.21,-6.75],[65.59,-7.81],[65.98,-8.2],[66.44,-8.27],[67.64,-7.95],[66.54,-10.36],[67.35,-12.88],[66.19,-12.43],[65.72,-12.44],[65.29,-12.78],[64.79,-13.79],[42.21,-12.07],[36.96,-11.49],[31.74,-10.73],[25.06,-9.57],[20.66,-8.56],[15.6,-7.05],[10.25,-5.15],[9.85,-5.22],[9.6,-5.41],[8.5,-6.98],[7.19,-8.33],[6.12,-9.14],[4.95,-9.82],[3.46,-10.44],[2.14,-10.79],[0.53,-10.99],[-1.07,-10.95],[-3.2,-10.52],[-4.45,-10.06],[-5.43,-9.57],[-6.34,-8.99],[-7.38,-8.15],[-8.84,-6.55],[-9.95,-4.7],[-10.67,-2.67],[-10.99,-0.53],[-10.88,1.62],[-10.36,3.71],[-9.43,5.66],[-8.15,7.39],[-6.55,8.84],[-4.7,9.95],[-2.67,10.67],[-0.53,10.99],[1.62,10.88],[3.71,10.36],[5.66,9.43],[7.39,8.15]],[[31.78,11.1],[31.23,10.72],[30.87,10.2],[30.69,9.56],[30.73,8.93],[30.99,8.32],[31.43,7.86],[32.1,7.54],[32.76,7.48],[49.84,11.22],[50.41,11.5],[50.87,11.98],[51.13,12.56],[51.18,13.22],[50.97,13.93],[50.5,14.51],[49.85,14.86],[49.11,14.93]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[9.96,-5.98],[9.56,-5.94],[9.2,-6.1],[7.59,-7.96],[5.88,-9.3],[4.2,-10.16],[2.41,-10.73],[0.27,-11.0],[-1.88,-10.84],[-3.95,-10.26],[-5.66,-9.43],[-7.39,-8.15],[-8.84,-6.55],[-9.95,-4.7],[-10.67,-2.67],[-10.99,-0.53],[-10.88,1.62],[-10.36,3.71],[-9.43,5.66],[-8.67,6.76],[-7.96,7.59],[-6.98,8.5],[-6.11,9.15],[-4.95,9.82],[-3.96,10.26],[-2.93,10.6],[-1.62,10.88],[-0.27,11.0],[1.35,10.92],[2.94,10.6],[4.45,10.06],[5.66,9.43],[6.77,8.67],[8.15,7.39],[9.24,6.01],[9.57,5.81],[9.89,5.79],[16.95,8.61],[20.31,9.79],[23.72,10.85],[28.88,12.2],[41.92,15.07],[51.56,16.84],[67.44,19.19],[74.45,20.34],[75.1,19.26],[75.54,18.95],[76.08,18.99],[77.13,19.59],[76.63,16.67],[78.03,14.15],[76.84,14.37],[76.32,14.24],[76.0,13.81],[75.76,12.58],[69.7,11.5],[63.68,10.19],[55.15,8.1],[54.86,7.97],[54.62,7.67],[54.54,7.28],[54.66,6.91],[54.94,6.63],[55.32,6.53],[61.6,7.05],[66.86,7.69],[70.54,4.85],[68.1,0.9],[58.92,-1.04],[52.77,-2.14],[48.9,-2.68],[45.02,-3.09],[34.62,-3.81],[34.2,-4.02],[33.97,-4.43],[34.03,-4.97],[34.23,-5.21],[34.51,-5.37],[41.75,-7.56],[57.87,-12.17],[63.46,-13.96],[71.4,-16.71],[73.53,-21.08],[69.41,-23.66],[61.22,-21.79],[55.53,-20.35],[37.8,-15.26],[24.02,-11.59],[20.83,-10.55],[17.68,-9.38],[13.79,-7.75]],[[31.81,2.31],[31.21,2.01],[30.77,1.55],[30.48,0.86],[30.46,0.19],[30.66,-0.42],[31.07,-0.95],[31.61,-1.29],[32.27,-1.44],[48.74,-0.25],[49.35,-0.05],[49.88,0.36],[50.22,0.91],[50.37,1.56],[50.26,2.3],[49.87,2.94],[49.27,3.39],[48.54,3.57]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]],[[[9.22,6.01],[9.66,5.72],[10.11,5.75],[13.76,7.39],[17.26,8.78],[20.8,9.98],[23.69,10.78],[36.83,13.71],[52.84,17.58],[57.98,18.6],[63.16,19.44],[67.08,16.61],[64.67,12.41],[56.07,10.1],[43.77,7.26],[38.58,5.98],[38.24,5.79],[38.05,5.55],[38.02,4.94],[38.29,4.57],[38.72,4.41],[63.53,2.6],[68.6,2.07],[73.65,1.35],[73.93,0.11],[74.26,-0.32],[74.79,-0.44],[75.96,-0.17],[74.63,-2.79],[75.22,-5.75],[74.16,-5.18],[73.62,-5.16],[73.18,-5.48],[72.58,-6.61],[57.77,-5.04],[50.33,-4.48],[45.16,-4.3],[44.86,-4.38],[44.61,-4.57],[44.42,-5.07],[44.59,-5.58],[44.96,-5.85],[52.87,-7.6],[60.03,-8.82],[70.42,-10.13],[73.65,-14.77],[69.37,-18.46],[38.45,-13.71],[32.77,-12.73],[27.13,-11.6],[23.14,-10.6],[19.22,-9.37],[15.35,-7.93],[9.94,-5.7],[9.54,-5.76],[9.28,-5.94],[8.15,-7.39],[6.77,-8.67],[5.66,-9.43],[4.46,-10.05],[3.19,-10.53],[1.61,-10.88],[-0.0,-11.0],[-1.62,-10.88],[-2.68,-10.67],[-3.95,-10.26],[-5.89,-9.29],[-6.97,-8.51],[-7.77,-7.78],[-9.15,-6.11],[-10.16,-4.2],[-10.79,-2.14],[-11.0,0.0],[-10.79,2.15],[-10.16,4.21],[-9.14,6.12],[-7.77,7.78],[-6.11,9.15],[-4.2,10.16],[-2.14,10.79],[0.0,11.0],[2.15,10.79],[4.21,10.16],[6.12,9.14],[7.78,7.77]],[[32.93,-5.89],[32.25,-6.02],[31.68,-6.36],[31.24,-6.9],[31.01,-7.53],[31.01,-8.23],[31.24,-8.85],[31.68,-9.39],[32.36,-9.77],[49.53,-13.18],[50.19,-13.15],[50.84,-12.88],[51.33,-12.44],[51.65,-11.82],[51.75,-11.05],[51.53,-10.3],[51.05,-9.69],[50.38,-9.31]],[[5.2,-5.2],[5.2,5.2],[-5.2,5.2],[-5.2,-5.2]]]]
for k,lp in enumerate(FANS):
    holes=[h for h in lp[1:] if max(abs(x) for x,y in h)>6.5 or max(abs(y) for x,y in h)>6.5]   # drop the square hole
    root=extrude("Daisy_Petal_%d"%(k+1),[[tuple(p) for p in lp[0]]]+[[tuple(p) for p in h] for h in holes],3.0)
    boolean(root,[cyl("bb%d"%k,10.4,ROOT_T-2.7,2.7,seg=60)],'UNION')
    boolean(root,[box("sq%d"%k,POSTS+0.4,POSTS+0.4,ROOT_T+2,-1)],'DIFFERENCE')
    parts["Daisy_Petal_%d"%(k+1)]=root
# ---------- base cup (holds the XIAO + some weight; the plant base drops into the rim) ----------
PR=6.05*K
bc=extrude("Base_Cup",[circle(PR+3.0,128),circle(PR-2.5,128)],30-3,3)
boolean(bc,[cyl("bf",PR+3.0,3.3,0,seg=128),extrude("lip",[circle(PR+3.0,128),circle(PR+0.4,128)],3.0,30)],'UNION')
boolean(bc,[box("usb",14,10,10,-1,0,PR+1),box("wire",8,8,6,29,0,PR+1)],'DIFFERENCE'); parts["Base_Cup"]=bc
# ---------- checks ----------
def check(o):
    bm=bmesh.new(); bm.from_mesh(o.data); nm=sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    d=o.dimensions; return dict(nm=nm,mm=[round(d.x),round(d.y),round(d.z)])
report={k:check(o) for k,o in parts.items()}
# ---------- assembly ----------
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

# remove the raw design-unit objects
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
