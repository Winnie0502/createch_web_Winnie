import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
OUT=sys.argv[-1]; SAMPLES=int(sys.argv[-2]); PCT=int(sys.argv[-3])
random.seed(23)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; col=sc.collection
sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='CENTIMETERS'; sc.unit_settings.scale_length=0.01

# ---------------- materials ----------------
def P(m): return m.node_tree.nodes["Principled BSDF"]
def mat(name,c,rough=0.5,emit=0.0,ec=None,sss=0.0,trans=0.0,coat=0.0,metal=0.0,ior=1.45):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=P(m)
    p.inputs["Base Color"].default_value=(*c,1); p.inputs["Roughness"].default_value=rough; p.inputs["IOR"].default_value=ior
    if sss: p.inputs["Subsurface Weight"].default_value=sss; p.inputs["Subsurface Radius"].default_value=(0.6,0.25,0.2)
    if trans: p.inputs["Transmission Weight"].default_value=trans
    if coat: p.inputs["Coat Weight"].default_value=coat
    if metal: p.inputs["Metallic"].default_value=metal
    if emit: p.inputs["Emission Color"].default_value=(*(ec or c),1); p.inputs["Emission Strength"].default_value=emit
    return m
M_PORC=mat("Porcelain",(0.93,0.90,0.85),rough=0.22,sss=0.25,coat=0.5)
M_PINK=mat("PinkPorcelain",(0.88,0.56,0.56),rough=0.28,sss=0.3,coat=0.35)
M_RGLASS=mat("RedGlass",(0.98,0.10,0.12),rough=0.05,trans=1.0,emit=0.35,ec=(1.0,0.06,0.08))
M_BLOOD=mat("PollutedLiquid",(0.32,0.0,0.015),rough=0.05,coat=1.0)
M_SMOKE=mat("SmokeGlass",(0.42,0.42,0.46),rough=0.03,trans=1.0)
M_GLOW=mat("RedGlowCore",(1.0,0.08,0.06),emit=3.2,ec=(1.0,0.08,0.06))
M_WIRE=mat("Wire",(0.06,0.05,0.05),rough=0.25,metal=0.7)
M_DROP=mat("Droplet",(0.98,0.98,1.0),rough=0.02,trans=1.0)
M_PUPIL=mat("Pupil",(1.0,0.05,0.07),rough=0.05,trans=0.6,emit=2.5,ec=(1.0,0.05,0.06))
M_DIMPLE=mat("Dimple",(0.62,0.08,0.10),rough=0.3,sss=0.4)
M_PLA=mat("WhitePLA",(0.86,0.86,0.84),rough=0.62)

H=Vector((0,-0.6,38.5)); HN=Vector((0,-1.7,1)).normalized()
def vein_mat(name):
    m=mat(name,(0.93,0.90,0.85),rough=0.22,sss=0.25,coat=0.5); nt=m.node_tree; p=P(m)
    tc=nt.nodes.new("ShaderNodeTexCoord")
    sub=nt.nodes.new("ShaderNodeVectorMath"); sub.operation='SUBTRACT'; sub.inputs[1].default_value=H
    nt.links.new(tc.outputs["Object"],sub.inputs[0])
    ln=nt.nodes.new("ShaderNodeVectorMath"); ln.operation='LENGTH'; nt.links.new(sub.outputs[0],ln.inputs[0])
    nz=nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=0.9; nz.inputs["Detail"].default_value=10; nt.links.new(tc.outputs["Object"],nz.inputs["Vector"])
    add=nt.nodes.new("ShaderNodeMath"); add.operation='MULTIPLY_ADD'; add.inputs[1].default_value=3.2
    nt.links.new(nz.outputs["Fac"],add.inputs[0]); nt.links.new(ln.outputs["Value"],add.inputs[2])
    mr=nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value=2.6; mr.inputs["From Max"].default_value=7.5
    nt.links.new(add.outputs[0],mr.inputs["Value"])
    vo=nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature='DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value=1.6; nt.links.new(tc.outputs["Object"],vo.inputs["Vector"])
    vr=nt.nodes.new("ShaderNodeMapRange"); vr.inputs["From Min"].default_value=0.0; vr.inputs["From Max"].default_value=0.045; vr.inputs["To Min"].default_value=1; vr.inputs["To Max"].default_value=0
    nt.links.new(vo.outputs["Distance"],vr.inputs["Value"])
    inv=nt.nodes.new("ShaderNodeMath"); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1.0; nt.links.new(mr.outputs["Result"],inv.inputs[1])
    vm=nt.nodes.new("ShaderNodeMath"); vm.operation='MULTIPLY'; nt.links.new(vr.outputs["Result"],vm.inputs[0])
    fade=nt.nodes.new("ShaderNodeMapRange"); fade.inputs["From Min"].default_value=3; fade.inputs["From Max"].default_value=10; fade.inputs["To Min"].default_value=0.9; fade.inputs["To Max"].default_value=0.0
    nt.links.new(ln.outputs["Value"],fade.inputs["Value"]); nt.links.new(fade.outputs["Result"],vm.inputs[1])
    mx=nt.nodes.new("ShaderNodeMath"); mx.operation='MAXIMUM'; mx.use_clamp=True; nt.links.new(inv.outputs[0],mx.inputs[0]); nt.links.new(vm.outputs[0],mx.inputs[1])
    mc=nt.nodes.new("ShaderNodeMix"); mc.data_type='RGBA'; mc.inputs["A"].default_value=(0.93,0.90,0.85,1); mc.inputs["B"].default_value=(0.55,0.02,0.04,1)
    nt.links.new(mx.outputs[0],mc.inputs["Factor"]); nt.links.new(mc.outputs["Result"],p.inputs["Base Color"])
    return m
M_PETAL=vein_mat("PetalVeins")

# ---------------- helpers ----------------
PARTS={}
def tag(ob,part): ob["part"]=part; PARTS.setdefault(part,[]).append(ob); return ob
def obj_from_bm(name,bm,mats,part,smooth=True,subd=1,solid=0.0):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    for p in me.polygons: p.use_smooth=smooth
    ob=bpy.data.objects.new(name,me); col.objects.link(ob)
    if solid: md=ob.modifiers.new("Thickness",'SOLIDIFY'); md.thickness=solid; md.offset=0.0
    if subd: md=ob.modifiers.new("Subd",'SUBSURF'); md.levels=subd; md.render_levels=subd
    return tag(ob,part)
def basis(x,y,z,o): return Matrix(((x.x,y.x,z.x,o.x),(x.y,y.y,z.y,o.y),(x.z,y.z,z.z,o.z),(0,0,0,1)))
def frame_yz(fwd,up,o):
    y=fwd.normalized(); z=(up-y*y.dot(up))
    if z.length<1e-4: z=y.orthogonal()
    z.normalize(); x=y.cross(z); return basis(x,y,z,o)
def grid(bm,f,nu,nv,M,mi=0):
    vs=[[bm.verts.new(M@Vector(f(i/nu,j/nv))) for i in range(nu+1)] for j in range(nv+1)]
    for j in range(nv):
        for i in range(nu):
            fc=bm.faces.new((vs[j][i],vs[j][i+1],vs[j+1][i+1],vs[j+1][i])); fc.material_index=mi
def catmull(ctrl,n):
    c=[ctrl[0]+(ctrl[0]-ctrl[1])]+list(ctrl)+[ctrl[-1]+(ctrl[-1]-ctrl[-2])]
    segs=len(ctrl)-1; out=[]
    for k in range(n+1):
        x=k/n*segs; i=min(int(x),segs-1); t=x-i
        p0,p1,p2,p3=c[i],c[i+1],c[i+2],c[i+3]
        out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    return out
def sweep(name,ctrl,nseg,nring,ab,m,part,up=Vector((0,-1,0)),subd=1,tw=lambda t:0.0):
    pts=catmull([Vector(c) for c in ctrl],nseg); bm=bmesh.new(); rings=[]; frames=[]
    for i,pt in enumerate(pts):
        t=i/nseg; T=(pts[min(i+1,nseg)]-pts[max(i-1,0)]).normalized()
        B=up.cross(T)
        if B.length<1e-3: B=Vector((1,0,0)).cross(T)
        B.normalize(); N=T.cross(B).normalized(); a=tw(t)
        B2=B*math.cos(a)+N*math.sin(a); N2=-B*math.sin(a)+N*math.cos(a)
        ra,rb=ab(t); frames.append((pt,T,B2,N2,ra,rb))
        rings.append([bm.verts.new(pt+B2*ra*math.cos(2*math.pi*k/nring)+N2*rb*math.sin(2*math.pi*k/nring)) for k in range(nring)])
    for i in range(nseg):
        for k in range(nring): bm.faces.new((rings[i][k],rings[i][(k+1)%nring],rings[i+1][(k+1)%nring],rings[i+1][k]))
    for r,rev in ((rings[0],True),(rings[-1],False)):
        c=bm.verts.new(sum((v.co for v in r),Vector())/len(r))
        for k in range(nring): bm.faces.new((r[(k+1)%nring],r[k],c) if rev else (r[k],r[(k+1)%nring],c))
    return obj_from_bm(name,bm,[m],part,subd=subd),frames
def add_sphere(bm,c,r,sc=(1,1,1),seg=20,ring=14,mi=0):
    res=bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=ring,radius=r,matrix=Matrix.Translation(c)@Matrix.Diagonal((*sc,1)))
    for v in res["verts"]:
        for f in v.link_faces: f.material_index=mi
    return res["verts"]
def add_cone(bm,base,d,r,L,seg=6):
    d=d.normalized(); M=frame_yz(d.orthogonal(),d,base+d*L*0.5)
    bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=True,segments=seg,radius1=r,radius2=0.0,depth=L,matrix=M)

# =============== A. BASE: polluted splash + smoke-glass leaves ===============
bm=bmesh.new()
bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=48,radius1=5.4,radius2=4.2,depth=1.3,matrix=Matrix.Translation((0,0,0.2)))
obj_from_bm("A_Splash_Pool",bm,[M_BLOOD],"A",subd=2)
for k in range(30):
    a=2*math.pi*k/30+random.uniform(-0.08,0.08); out=Vector((math.cos(a),math.sin(a),0)); r0=random.uniform(3.8,5.0)
    p0=out*r0+Vector((0,0,0.6)); L=random.uniform(2.5,6.0); h=random.uniform(1.0,3.6)
    ctrl=[p0,p0+out*L*0.35+Vector((0,0,h*0.9)),p0+out*L*0.75+Vector((0,0,h)),p0+out*L+Vector((0,0,h*random.uniform(0.2,0.8)))]
    ob,fr=sweep(f"A_Splash_{k:02d}",ctrl,14,8,lambda t:((0.62-0.42*t),(0.62-0.42*t)),M_BLOOD,"A",up=Vector((0,0,1)))
    bmd=bmesh.new(); add_sphere(bmd,fr[-1][0]+fr[-1][1]*0.15,random.uniform(0.32,0.5),seg=12,ring=8); obj_from_bm(f"A_SplashTip_{k:02d}",bmd,[M_BLOOD],"A",subd=1)
bm=bmesh.new()
for k in range(26):
    a=random.uniform(0,2*math.pi); r=random.uniform(4,12)
    add_sphere(bm,Vector((math.cos(a)*r,math.sin(a)*r*0.8,random.uniform(-0.3,5))),random.uniform(0.1,0.32),seg=10,ring=6)
obj_from_bm("R_FlyingDroplets",bm,[M_BLOOD],"render",subd=1)

def glass_leaf(name,ang,L,W):
    out=Vector((math.cos(ang),math.sin(ang),0)); base=out*1.2+Vector((0,0,1.0))
    M=frame_yz(out,Vector((0,0,1)),base)
    tw=random.uniform(-0.25,0.25)
    def f(u,v):
        s=u*2-1; w=W*0.5*math.sin(min(v,1)*math.pi)**0.6*(1-0.2*v)
        z=L*(0.45*v-0.75*v*v)+0.22*w*abs(s)**1.5+tw*w*s
        return (s*w,L*v,z)
    bm=bmesh.new(); grid(bm,f,8,16,M,0)
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    for v in bm.verts: v.co.z+=random.uniform(-0.12,0.12)
    obj_from_bm(name,bm,[M_SMOKE],"A",smooth=False,subd=0,solid=0.32)
    rib=[M@Vector(f(0.5,v))+Vector((0,0,0.2)) for v in (0.03,0.3,0.6,0.85,0.97)]
    sweep(name+"_Vein",rib,24,6,lambda t:(0.09*(1-0.6*t),0.09*(1-0.6*t)),M_GLOW,"render",up=Vector((0,0,1)))
for k in range(7):
    glass_leaf(f"A_GlassLeaf_{k}",2*math.pi*k/7-math.pi/2+math.pi/7+random.uniform(-0.08,0.08),random.uniform(16,21),random.uniform(5.5,7.0))

# =============== B. STEM: beaded column with eyes + veins carrying polluted water ===============
stem_ctrl=[Vector(c) for c in [(0,0,1.4),(0.8,0,9),(-1.0,0,18),(0.6,-0.3,27),(0,-0.5,34.5)]]
spine=catmull(stem_ctrl,60)
def spine_at(t): return spine[min(60,int(round(t*60)))]
bm=bmesh.new(); pupils=bmesh.new()
lv=24
for i in range(lv):
    t=i/(lv-1); c0=spine_at(t)
    r=0.95+0.75*math.sin(math.pi*(0.2+t*0.75))**2+0.25*math.sin(i*1.7)
    for j in range(2):
        th=i*1.15+j*math.pi; off=Vector((math.cos(th),math.sin(th)*0.8,0))*r*0.55
        c=c0+off+Vector((0,0,random.uniform(-0.15,0.15)))
        rr=r*random.uniform(0.85,1.1)
        verts=add_sphere(bm,c,rr,sc=(1,1,0.88),seg=22,ring=14)
        if (i+j)%3==0 and 0.08<t<0.9:
            e=(Vector((random.uniform(-0.6,0.6),-1,random.uniform(-0.2,0.3)))+off.normalized()*0.6).normalized()
            ca=math.cos(0.62)
            for v in verts:
                d=(v.co-c); dn=d.normalized(); cs=dn.dot(e)
                if cs>ca:
                    k=(cs-ca)/(1-ca); v.co=c+dn*d.length*(1-0.42*k**0.8)
                    for f in v.link_faces:
                        if all(((w.co-c).normalized().dot(e))>ca for w in f.verts): f.material_index=1
            add_sphere(pupils,c+e*rr*0.62,rr*0.27,seg=12,ring=8)
obj_from_bm("B_BeadedStem",bm,[M_PORC,M_DIMPLE],"B",subd=1)
obj_from_bm("B_EyePupils",pupils,[M_PUPIL],"B",subd=1)

for j in range(6):
    ph=j*2*math.pi/6+random.uniform(-0.2,0.2); turns=random.uniform(1.1,1.9); top=random.uniform(9,20); ctrl=[]
    for k in range(13):
        t=k/12; z=1.3+t*(top-1.3); c=spine_at(z/36)
        R=2.2+1.4*math.sin(t*math.pi*2+ph)**2+(2.2 if (k==6 and j%2==0) else 0)
        a=ph+t*turns*2*math.pi; ctrl.append(Vector((c.x+math.cos(a)*R,c.y+math.sin(a)*R*0.85,z)))
    ctrl.append(spine_at((top+1.5)/36)+Vector((0,0,0)))
    sweep(f"B_Vein_{j}",ctrl,70,10,lambda t:(0.34,0.34),M_RGLASS,"B")
    sweep(f"R_VeinCore_{j}",ctrl,70,6,lambda t:(0.11,0.11),M_GLOW,"render")

# =============== C. HEAD: porcelain bloom with veined petals, berry cluster, bulb ===============
bm=bmesh.new()
add_sphere(bm,H-HN*2.0,2.5,sc=(1,1,0.9),seg=24,ring=16)
obj_from_bm("C_Bulb",bm,[M_PORC],"C",subd=1)
sweep("C_Neck",[spine[-3],spine[-1],H-HN*1.8],8,12,lambda t:(1.2+0.3*t,1.2+0.3*t),M_PORC,"C")
u1=HN.orthogonal().normalized(); u2=HN.cross(u1)
def petal_f(L,W,cup,curl,notch,seed):
    rr=random.Random(seed); ph=rr.uniform(0,6)
    def f(u,v):
        s=u*2-1
        w=W*0.5*(0.22+0.78*math.sin(min(1,v*1.02)*math.pi*0.6)**0.55)
        y=L*v*(1-0.07*s*s*v**3)
        if notch and v>0.82: y-=notch*L*max(0,1-abs(s-0.15)*3.5)*(v-0.82)/0.18
        z=cup*L*(s*s)*v+0.05*L*v*v-curl*L*max(0,v-0.55)**2+0.025*L*v**2*math.sin(s*5+ph)
        return (s*w,y,z)
    return f
# fasciated (fused) daisy head: a wavy "caterpillar" disk with a fringe of petals
def floret_mat(name,c1,c2,emit):
    m=mat(name,c1,rough=0.45,coat=0.4); nt=m.node_tree; p=P(m)
    tc=nt.nodes.new("ShaderNodeTexCoord")
    vo=nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value=6.5; nt.links.new(tc.outputs["Object"],vo.inputs["Vector"])
    cr=nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color=(*c2,1); cr.color_ramp.elements[1].color=(*c1,1); cr.color_ramp.elements[1].position=0.5
    nt.links.new(vo.outputs["Distance"],cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"],p.inputs["Base Color"])
    nt.links.new(cr.outputs["Color"],p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value=emit
    bu=nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value=1.0; bu.inputs["Distance"].default_value=0.35
    nt.links.new(vo.outputs["Distance"],bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"],p.inputs["Normal"])
    return m
M_FLORET=floret_mat("FusedFlorets",(0.86,0.22,0.08),(0.22,0.01,0.02),0.25)
M_SUNDISK=floret_mat("SunDisk",(0.45,0.06,0.05),(0.08,0.0,0.01),0.1)
right=Vector((1,0,0)); upip=HN.cross(right).normalized()
xs=[-7.8,-4.5,-1.5,1.5,4.5,7.8]
dspine=[H+HN*0.6+right*x+upip*(2.3*math.sin(x*0.5+0.5)) for x in xs]
def disk_ab(t): s=max(0.35,math.sin(math.pi*t)**0.35); return (2.3*s,1.15*s)
disk,DF=sweep("C_FusedDisk",dspine,48,16,disk_ab,M_FLORET,"C",up=HN)
bm=bmesh.new(); nsd=len(DF)
for i in range(nsd):
    pt,T,B,N,a,b=DF[i]
    for side in (1,-1):
        for layer in (0,1):
            if random.random()<0.15: continue
            lift=math.radians(random.uniform(4,22)+layer*18); out=(B*side*math.cos(lift)+HN*math.sin(lift)).normalized()
            Lp=random.uniform(3.6,5.0)*(1-0.15*layer); M=frame_yz(out,HN,pt+B*side*a*0.85)@Matrix.Rotation(random.uniform(-0.2,0.2),4,'Z')
            grid(bm,petal_f(Lp,random.uniform(0.95,1.25),0.05,random.uniform(0.1,0.5),0,i*13+side*3+layer),4,8,M,0)
for end,sgn in ((DF[0],-1),(DF[-1],1)):
    pt,T,B,N,a,b=end
    for k in range(11):
        ang=-math.pi/2+math.pi*k/10; out=(T*sgn*math.cos(ang)+B*math.sin(ang)); out=(out.normalized()*0.92+HN*0.25).normalized()
        grid(bm,petal_f(random.uniform(3.8,5.0),random.uniform(0.95,1.2),0.05,0.3,0,k*7+sgn),4,8,frame_yz(out,HN,pt+out*a*0.6),0)
obj_from_bm("C_DaisyPetals",bm,[M_PETAL],"C",subd=1,solid=0.3)
# ring of small mutated sunflower heads around the fused disk
def small_head(name,pos,normal,size,seed):
    rr=random.Random(seed); bm=bmesh.new()
    M=frame_yz(normal.orthogonal(),normal,pos)
    add_sphere(bm,Vector((0,0,0)),size,sc=(1,1,0.45),seg=18,ring=10)
    bmesh.ops.transform(bm,matrix=M,verts=bm.verts[:])
    nr=rr.randint(11,15)
    for k in range(nr):
        ang=2*math.pi*k/nr+rr.uniform(-0.12,0.12)
        out=(M.to_3x3()@Vector((math.cos(ang),math.sin(ang),rr.uniform(0.0,0.3)))).normalized()
        grid(bm,petal_f(size*rr.uniform(1.5,2.3),size*0.62,0.08,rr.uniform(0.2,0.8),0,seed*17+k),3,6,frame_yz(out,normal,pos+out*size*0.8),1)
    return obj_from_bm(name,bm,[M_SUNDISK,M_PINK],"C",subd=1,solid=0.24)
k=0
for t,side in [(0.03,1),(0.22,1),(0.45,1),(0.68,1),(0.95,1),(0.12,-1),(0.38,-1),(0.62,-1),(0.86,-1)]:
    i=int(t*(nsd-1)); pt,T,B,N,a,b=DF[i]
    pos=pt+B*side*(a+3.4+random.uniform(-0.5,0.5))-HN*random.uniform(0.3,0.9)
    nn=(HN+B*side*0.5).normalized()
    small_head(f"C_SunHead_{k}",pos,nn,random.uniform(1.0,1.45),k*31); k+=1

# toothed mouth (flytrap) in red glass
def mouth(name,pos,fwd,up,size,open_deg,seed,part="C"):
    rr=random.Random(seed); A=frame_yz(fwd,up,pos)
    R=size; Wd=size*1.05; bul=size*0.45; th=size*0.08; half=math.radians(open_deg)/2
    def rot(sign,p):
        a=sign*half; return Vector((p.x,p.y*math.cos(a)-p.z*math.sin(a),p.y*math.sin(a)+p.z*math.cos(a)))
    def lobe(sign,inner):
        def f(u,v):
            s=u*2-1; e=Wd*max(0.0,1-s*s)**0.5
            p=Vector((R*s,e*v+size*0.05,sign*(bul*math.sin(math.pi*v)*max(0,1-s*s)**0.6-(th if inner else 0))))
            return tuple(rot(sign,p))
        return f
    bm=bmesh.new()
    for sign in (1,-1): grid(bm,lobe(sign,False),12,8,A,0)
    obj_from_bm(name,bm,[M_RGLASS],part,subd=1,solid=0.22)
    bm=bmesh.new()
    for sign in (1,-1): grid(bm,lobe(sign,True),12,8,A,0)
    obj_from_bm(name+"_Flesh",bm,[M_BLOOD],part,subd=1,solid=0.15)
    bs=bmesh.new(); bt=bmesh.new()
    for sign in (1,-1):
        for i in range(15):
            s=-0.9+1.8*i/14; e=Wd*max(0,1-s*s)**0.5
            add_cone(bs,A@rot(sign,Vector((R*s,e+size*0.05,0))),A.to_3x3()@rot(sign,Vector((s*0.7,0.7,sign*0.8))),size*0.12,size*rr.uniform(0.45,0.8))
        for i in range(9):
            s=-0.75+1.5*i/8; e=Wd*max(0,1-s*s)**0.5
            add_cone(bt,A@rot(sign,Vector((R*s,e*0.9+size*0.05,-sign*th*0.6))),A.to_3x3()@rot(sign,Vector((0,0.25,-sign))),size*0.13,size*rr.uniform(0.25,0.4),seg=6)
    obj_from_bm(name+"_Spikes",bs,[M_RGLASS],part,subd=0)
    obj_from_bm(name+"_Teeth",bt,[M_PORC],part,subd=1)
sweep("C_MouthStalk",[spine_at(0.82),spine_at(0.82)+Vector((3,-1,1.5)),Vector((7.2,-2.4,32.6))],16,10,lambda t:(0.55-0.15*t,0.55-0.15*t),M_PORC,"C")
mouth("C_Mouth",Vector((8.2,-3.0,33.0)),Vector((0.7,-1,0.25)),Vector((0,0,1)),2.7,46,5)
# two more flytrap mouths growing out of the stem
sweep("B_MouthStalk_L",[spine_at(0.66),spine_at(0.66)+Vector((-2.5,-1,0.8)),Vector((-6.6,-2.4,24.6))],16,10,lambda t:(0.55-0.15*t,0.55-0.15*t),M_PORC,"B")
mouth("B_Mouth_L",Vector((-7.7,-3.1,25.0)),Vector((-0.75,-1,0.2)),Vector((0,0,1)),2.4,52,6,part="B")
sweep("B_MouthStalk_R",[spine_at(0.42),spine_at(0.42)+Vector((2.6,-1,0.4)),Vector((6.4,-2.6,15.4))],16,10,lambda t:(0.55-0.15*t,0.55-0.15*t),M_PORC,"B")
mouth("B_Mouth_R",Vector((7.4,-3.3,15.6)),Vector((0.7,-1,-0.05)),Vector((0,0,1)),2.1,38,7,part="B")

# serrated fronds
def frond(name,ctrl,m,width,part="C",seed=0):
    rr=random.Random(seed)
    ob,fr=sweep(name,ctrl,40,10,lambda t:(width*(1-t)**0.75+0.12,0.26*(1-0.5*t)),m,part)
    bm=bmesh.new()
    for i in range(3,len(fr)-1,2):
        pt,T,B,N,a,b=fr[i]; t=i/(len(fr)-1)
        for side in (1,-1):
            if rr.random()<0.2: continue
            d=(B*side+T*0.9).normalized()
            add_cone(bm,pt+B*side*a*0.8,d,0.2*(1-0.5*t)+0.06,(0.5+1.4*(1-t))*rr.uniform(0.6,1.1))
    obj_from_bm(name+"_Thorns",bm,[m],part,subd=0)
frond("C_Frond_L",[(-0.8,-0.6,33.5),(-6,-1.0,36.5),(-12,-1.6,33.5),(-16.5,-2.2,26.5)],M_RGLASS,1.0,seed=1)
frond("C_Frond_R",[(1.0,-0.6,35.5),(5.5,-1.0,39.5),(10.5,-1.4,43.0),(16.0,-1.8,46.5)],M_PINK,0.9,seed=2)
frond("C_Frond_RD",[(1.0,-0.4,31.5),(5.5,-1.2,29.0),(9.5,-1.8,24.5),(12.0,-2.3,20.0)],M_PINK,0.7,seed=3)
frond("C_Frond_LU",[(-1.0,-0.7,36.5),(-4.5,-1.2,41.0),(-8.5,-1.5,43.5),(-11.5,-1.6,44.0)],M_RGLASS,0.7,seed=4)

# =============== render-only fine details ===============
for k in range(10):
    a=random.uniform(0,2*math.pi); d=Vector((math.cos(a),math.sin(a)*0.6-0.2,0)).normalized()
    st=H+HN*random.uniform(0.5,2.5)+d*random.uniform(0.5,2.5)
    end=st+d*random.uniform(6,12)+Vector((0,0,random.uniform(6,12)))
    ctrl=[st,st+d*2+Vector((0,0,3.5)),(st+end)/2+Vector((0,0,1.5)),end]
    ob,fr=sweep(f"R_Filament_{k}",ctrl,24,5,lambda t:(0.04,0.04),M_WIRE,"render",subd=0)
    bmd=bmesh.new(); add_sphere(bmd,fr[-1][0],random.uniform(0.25,0.38),seg=14,ring=10); obj_from_bm(f"R_Drop_{k}",bmd,[M_DROP],"render",subd=1)
for s,(sx,z0,z1) in enumerate([(1,12,26),(-1,6,17)]):
    ctrl=[spine_at(z0/36)+Vector((sx*1.6,-1.2,0)),spine_at((z0+z1)/72)+Vector((sx*3.2,-1.8,0)),spine_at(z1/36)+Vector((sx*2.2,-1.6,0))]
    ob,fr=sweep(f"R_Sprig_{s}",ctrl,20,5,lambda t:(0.06,0.06),M_PORC,"render",subd=0)
    bmf=bmesh.new()
    for i in range(1,len(fr),2):
        pt=fr[i][0]+Vector((random.uniform(-.6,.6),-0.3,random.uniform(-.4,.4)))
        for p in range(5):
            a=2*math.pi*p/5; add_sphere(bmf,pt+Vector((math.cos(a)*0.28,-0.05,math.sin(a)*0.28)),0.2,sc=(1,0.35,1),seg=8,ring=6)
    obj_from_bm(f"R_SprigFlowers_{s}",bmf,[M_PORC],"render",subd=1)

# =============== save model ===============
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/mutant_bloom_v3.blend")
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=OUT+"/mutant_bloom_v3.fbx",use_selection=True,apply_unit_scale=True,use_mesh_modifiers=True)
# printable parts → STL (≈ 25 cm tall: 1 scene cm → 6 mm)
for part,label in (("A","base_splash_leaves"),("B","stem_beads_veins"),("C","head_bloom_mouth_fronds")):
    bpy.ops.object.select_all(action='DESELECT')
    for o in PARTS.get(part,[]): o.select_set(True)
    try:
        bpy.ops.wm.stl_export(filepath=f"{OUT}/v3_print_part_{part}_{label}.stl",export_selected_objects=True,apply_modifiers=True,global_scale=6.0)
    except Exception as e: print("STL export failed",e)

# =============== art render ===============
wd=bpy.data.worlds.new("W"); sc.world=wd; wd.use_nodes=True; bgn=wd.node_tree.nodes["Background"]; bgn.inputs[0].default_value=(0,0,0,1); bgn.inputs[1].default_value=0
aim=bpy.data.objects.new("Aim",None); col.objects.link(aim); aim.location=(0,0,20.5)
cd=bpy.data.cameras.new("Cam"); cam=bpy.data.objects.new("Cam",cd); col.objects.link(cam); sc.camera=cam
cam.location=(5,-100,25); cd.lens=50; cam.constraints.new('TRACK_TO').target=aim
def light(name,loc,energy,color,size):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.color=color; ld.size=size
    ob=bpy.data.objects.new(name,ld); col.objects.link(ob); ob.location=loc; ob.constraints.new('TRACK_TO').target=aim; return ob
L=[light("Key",(-30,-62,58),14000,(1.0,0.95,0.9),36),light("RimRed",(26,26,34),7000,(1.0,0.12,0.12),26),
   light("RimCool",(-30,30,44),3500,(0.6,0.72,1.0),22),light("Top",(0,-6,80),2500,(1,1,1),20),light("Under",(0,-30,-6),900,(1.0,0.3,0.3),30)]
c=sc.cycles; c.samples=SAMPLES; c.device='CPU'; c.max_bounces=16; c.transmission_bounces=14; c.glossy_bounces=8; c.transparent_max_bounces=16
try: c.use_denoising=True
except Exception: pass
sc.render.resolution_x=1080; sc.render.resolution_y=1350; sc.render.resolution_percentage=PCT
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='PNG'; sc.render.engine='CYCLES'
sc.render.filepath=OUT+"/v3_art_raw.png"; bpy.ops.render.render(write_still=True)

# =============== print preview: white PLA, printable parts only ===============
for o in PARTS.get("render",[]): o.hide_render=True
sc.view_layers[0].material_override=M_PLA
bgn.inputs[0].default_value=(0.16,0.16,0.17,1); bgn.inputs[1].default_value=1.0
for l in L: l.data.color=(1,1,1)
L[1].data.energy=2500; L[4].data.energy=300
c.samples=max(16,SAMPLES//3)
sc.render.filepath=OUT+"/v3_print_raw.png"; bpy.ops.render.render(write_still=True)
