import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
OUT=sys.argv[-1]; random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; col=sc.collection
sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='CENTIMETERS'; sc.unit_settings.scale_length=0.01

# ---------------- materials ----------------
def P(m): return m.node_tree.nodes["Principled BSDF"]
def mat(name,c,rough=0.6,emit=0.0,ec=None,sss=0.0,trans=0.0,coat=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=P(m)
    p.inputs["Base Color"].default_value=(*c,1); p.inputs["Roughness"].default_value=rough
    if sss: p.inputs["Subsurface Weight"].default_value=sss
    if trans: p.inputs["Transmission Weight"].default_value=trans
    if coat: p.inputs["Coat Weight"].default_value=coat
    if emit: p.inputs["Emission Color"].default_value=(*(ec or c),1); p.inputs["Emission Strength"].default_value=emit
    return m

def ramp_mat(name,stops,axis_range,emit=0.0,rough=0.55,sss=0.0,noise=0.0):
    m=mat(name,(1,1,1),rough=rough,sss=sss); nt=m.node_tree; p=P(m)
    tc=nt.nodes.new("ShaderNodeTexCoord"); sep=nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"],sep.inputs[0])
    mr=nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value=axis_range[0]; mr.inputs["From Max"].default_value=axis_range[1]
    src=sep.outputs["Z"]
    if noise:
        nz=nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=0.35; nz.inputs["Detail"].default_value=6
        nt.links.new(tc.outputs["Object"],nz.inputs["Vector"])
        mx=nt.nodes.new("ShaderNodeMath"); mx.operation='MULTIPLY_ADD'; mx.inputs[1].default_value=noise*(axis_range[1]-axis_range[0])
        nt.links.new(nz.outputs["Fac"],mx.inputs[0]); nt.links.new(sep.outputs["Z"],mx.inputs[2]); src=mx.outputs[0]
    nt.links.new(src,mr.inputs["Value"])
    cr=nt.nodes.new("ShaderNodeValToRGB"); el=cr.color_ramp.elements
    el[0].position=stops[0][0]; el[0].color=(*stops[0][1],1); el[1].position=stops[-1][0]; el[1].color=(*stops[-1][1],1)
    for pos,c in stops[1:-1]:
        e=el.new(pos); e.color=(*c,1)
    nt.links.new(mr.outputs["Result"],cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"],p.inputs["Base Color"])
    if emit: nt.links.new(cr.outputs["Color"],p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value=emit
    return m

def floret_mat(name,c1,c2,emit):
    m=mat(name,c1,rough=0.85); nt=m.node_tree; p=P(m)
    tc=nt.nodes.new("ShaderNodeTexCoord")
    vo=nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value=7.0; nt.links.new(tc.outputs["Object"],vo.inputs["Vector"])
    cr=nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color=(*c2,1); cr.color_ramp.elements[1].color=(*c1,1); cr.color_ramp.elements[1].position=0.55
    nt.links.new(vo.outputs["Distance"],cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"],p.inputs["Base Color"])
    nt.links.new(cr.outputs["Color"],p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value=emit
    bu=nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value=1.0; bu.inputs["Distance"].default_value=0.4
    nt.links.new(vo.outputs["Distance"],bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"],p.inputs["Normal"])
    return m

M_STEM=ramp_mat("Stem",[(0.0,(0.22,0.07,0.30)),(0.32,(0.38,0.18,0.36)),(0.55,(0.42,0.50,0.18)),(1.0,(0.58,0.66,0.24))],(0,38),emit=0.08,rough=0.5,sss=0.15,noise=0.12)
M_LUMP=mat("Lump",(0.60,0.36,0.48),rough=0.35,sss=0.35,emit=0.05)
M_FLORET=floret_mat("Florets",(0.95,0.52,0.06),(0.30,0.12,0.02),emit=0.35)
M_DISK=floret_mat("SmallDisk",(0.62,0.40,0.06),(0.18,0.10,0.02),emit=0.15)
M_PETAL_W=mat("PetalCream",(0.96,0.92,0.80),rough=0.5,sss=0.2,emit=0.18,ec=(1.0,0.95,0.82))
M_PETAL_Y=mat("PetalYellow",(1.0,0.70,0.08),rough=0.5,emit=0.45,ec=(1.0,0.62,0.05))
M_LOBE_OUT=mat("LobeOuter",(0.55,0.66,0.16),rough=0.45,emit=0.12,ec=(0.7,0.85,0.2))
M_LOBE_IN=mat("LobeInner",(0.72,0.12,0.16),rough=0.25,sss=0.4,coat=0.5)
M_SPIKE=mat("Spikes",(0.78,0.86,0.28),rough=0.5,emit=0.25,ec=(0.8,0.95,0.3))
M_TOOTH=mat("Teeth",(0.93,0.88,0.76),rough=0.3,sss=0.1,coat=0.3)
M_FRUIT=mat("Fruit",(0.86,0.90,0.76),rough=0.35,sss=0.4)
M_NODULE=mat("Nodule",(0.98,0.52,0.36),rough=0.25,sss=0.5,coat=0.6)
M_PUPIL=mat("Pupil",(0.55,0.01,0.03),rough=0.08,coat=1.0)
M_HAIR=mat("Hair",(0.45,0.36,0.16),rough=0.7)
M_SEPAL=mat("Sepal",(0.30,0.52,0.30),rough=0.6)
M_LEAF=ramp_mat("Leaf",[(0.0,(0.34,0.10,0.38)),(0.5,(0.42,0.30,0.30)),(0.75,(0.42,0.50,0.22)),(1.0,(0.50,0.60,0.24))],(0,30),emit=0.06,rough=0.6,noise=0.6)
M_GLASS=bpy.data.materials.new("Glass"); M_GLASS.use_nodes=True
_nt=M_GLASS.node_tree; _nt.nodes.remove(_nt.nodes["Principled BSDF"]); _o=_nt.nodes["Material Output"]
_tr=_nt.nodes.new("ShaderNodeBsdfTransparent"); _gl=_nt.nodes.new("ShaderNodeBsdfGlossy"); _gl.inputs["Roughness"].default_value=0.04
_lw=_nt.nodes.new("ShaderNodeLayerWeight"); _lw.inputs["Blend"].default_value=0.25
_mx=_nt.nodes.new("ShaderNodeMixShader"); _nt.links.new(_lw.outputs["Fresnel"],_mx.inputs[0]); _nt.links.new(_tr.outputs[0],_mx.inputs[1]); _nt.links.new(_gl.outputs[0],_mx.inputs[2]); _nt.links.new(_mx.outputs[0],_o.inputs["Surface"])
M_WATER=mat("MurkyWater",(0.40,0.38,0.10),rough=0.2,sss=0.3,emit=0.6,ec=(0.42,0.40,0.10))
M_OIL=mat("OilFilm",(0.05,0.05,0.04),rough=0.05)
try:
    P(M_OIL).inputs["Thin Film Thickness"].default_value=520; P(M_OIL).inputs["Thin Film IOR"].default_value=1.45
    P(M_OIL).inputs["Metallic"].default_value=0.2
except Exception: pass

# ---------------- helpers ----------------
def obj_from_bm(name,bm,mats,smooth=True,subd=1):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    ob=bpy.data.objects.new(name,me); col.objects.link(ob)
    if subd: md=ob.modifiers.new("Subd",'SUBSURF'); md.levels=subd; md.render_levels=subd
    return ob

def basis(x,y,z,o): # columns
    return Matrix(((x.x,y.x,z.x,o.x),(x.y,y.y,z.y,o.y),(x.z,y.z,z.z,o.z),(0,0,0,1)))
def frame_yz(fwd,up,o):
    y=fwd.normalized(); z=(up-y*y.dot(up)).normalized(); x=y.cross(z); return basis(x,y,z,o)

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

def sweep(name,ctrl,nseg,nring,ab,upf,tw,m,subd=1,cap=True):
    pts=catmull([Vector(c) for c in ctrl],nseg); bm=bmesh.new(); rings=[]; frames=[]
    for i,pt in enumerate(pts):
        t=i/nseg
        T=(pts[min(i+1,nseg)]-pts[max(i-1,0)]).normalized()
        up=upf(t); B=up.cross(T)
        if B.length<1e-4: B=Vector((1,0,0)).cross(T)
        B.normalize(); N=T.cross(B).normalized()
        a=tw(t); B2=B*math.cos(a)+N*math.sin(a); N2=-B*math.sin(a)+N*math.cos(a)
        ra,rb=ab(t); frames.append((pt,T,B2,N2,ra,rb))
        rings.append([bm.verts.new(pt+B2*ra*math.cos(2*math.pi*k/nring)+N2*rb*math.sin(2*math.pi*k/nring)) for k in range(nring)])
    for i in range(nseg):
        for k in range(nring):
            bm.faces.new((rings[i][k],rings[i][(k+1)%nring],rings[i+1][(k+1)%nring],rings[i+1][k]))
    if cap:
        for r,rev in ((rings[0],True),(rings[-1],False)):
            c=bm.verts.new(sum((v.co for v in r),Vector())/len(r))
            for k in range(nring):
                f=(r[k],r[(k+1)%nring],c) if not rev else (r[(k+1)%nring],r[k],c)
                bm.faces.new(f)
    return obj_from_bm(name,bm,[m],subd=subd),frames

def sphere(name,loc,r,m,scale=(1,1,1),seg=24,ring=16):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=ring,radius=r)
    for v in bm.verts: v.co=Vector((v.co.x*scale[0],v.co.y*scale[1],v.co.z*scale[2]))+Vector(loc)
    return obj_from_bm(name,bm,[m],subd=0)

def cone_into(bm,base,dirv,r,length,mi,seg=6):
    d=dirv.normalized(); M=frame_yz(d.orthogonal(),d,base+d*length*0.5)  # z axis = d
    bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=True,segments=seg,radius1=r,radius2=0.0,depth=length,matrix=M)
    for f in bm.faces:
        if f.material_index==0 and not f.tag: pass
    return

# ---------------- main stem (fasciated, flat ribbon, twisting) ----------------
stem_ctrl=[(0,0,1.5),(0.6,0,9),(-1.6,0,18),(1.4,-0.4,28),(1.0,-1.4,36.5)]
def stem_ab(t): return (0.85+3.2*t**2.2, 0.75-0.25*t)
stem,SF=sweep("Stem_Fasciated",stem_ctrl,40,14,stem_ab,lambda t:Vector((0,-1,0)),lambda t:0.35*math.sin(t*3.2),M_STEM)
def stem_at(t):
    i=min(len(SF)-1,int(t*(len(SF)-1))); return SF[i]

# tumours on the stem
bm=bmesh.new()
for k in range(14):
    t=random.uniform(0.1,0.92); pt,T,B,N,a,b=stem_at(t)
    side=random.uniform(-0.75,0.75); c=pt+B*a*side+N*b*0.55*(-1)
    r=random.uniform(0.8,1.8)*(0.7+t*0.6)
    bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=10,radius=r,matrix=Matrix.Translation(c)@Matrix.Diagonal((1,1,random.uniform(0.7,1.2),1)))
obj_from_bm("Tumours",bm,[M_LUMP],subd=1)

# ---------------- leaves (rolled, drooping) ----------------
def leaf(name,pos,fwd,L,W,curl,droop):
    tgt=Vector((0,-1,0.5)); M=frame_yz(fwd,tgt,pos)
    k=max(0.05,curl*2.2); tw=random.uniform(-0.5,0.5)
    def f(u,v):
        s=u*2-1; w=W*0.5*math.sin(min(v,1)*math.pi)**0.65*(1-0.25*v)
        x=(w/k)*math.sin(k*s); z=(w/k)*(1-math.cos(k*s)) - droop*L*v*v + tw*w*s*v
        return (x,L*v,z)
    bm=bmesh.new(); grid(bm,f,6,12,M,0); return obj_from_bm(name,bm,[M_LEAF],subd=1)
for k,(t,side) in enumerate([(0.12,1),(0.2,-1),(0.33,1),(0.42,-1),(0.58,1),(0.7,-1)]):
    pt,T,B,N,a,b=stem_at(t)
    fwd=(B*side*1.0+T*0.9+Vector((0,-0.35,0))).normalized()
    L=random.uniform(9,14)*(1.15-t*0.5)
    leaf(f"Leaf_{k+1:02d}",pt+B*side*a*0.8,fwd,L,L*0.6,curl=random.uniform(0.55,0.95),droop=random.uniform(0.35,0.6))

# ---------------- fused (fasciated) flower head ----------------
top=SF[-1][0]
n=Vector((0,-1,0.55)).normalized(); right=Vector((1,0,0)); upip=n.cross(right).normalized()
C=top+n*1.2+upip*1.5
xs=[-10.5,-6,-2,2,6,10.5]
spine=[C+right*x+upip*(2.8*math.sin(x*0.42+0.6)) for x in xs]
def head_ab(t): s=max(0.32,math.sin(math.pi*t)**0.35); return (2.7*s,1.25*s)
head,HF=sweep("Head_FusedDisk",spine,48,16,head_ab,lambda t:n,lambda t:0.0,M_FLORET,subd=1)
# a short neck from the stem into the disk
sweep("Neck",[top-SF[-1][1]*1.0,top+SF[-1][1]*0.8,C-n*0.4],8,10,lambda t:(2.4-0.6*t,1.3),lambda t:Vector((0,-1,0)),lambda t:0,M_STEM)

def petal_f(L,W,curl,rag,seed):
    rr=random.Random(seed); ph=rr.uniform(0,6); cut=rr.random()<rag
    def f(u,v):
        s=u*2-1; vv=v*(0.8 if cut else 1.0)
        w=W*0.5*(0.25+0.75*math.sin(min(1,vv*1.08)*math.pi*0.62)**0.6)
        y=L*vv*(1-0.08*s*s*vv**3)
        z=curl*L*vv*vv+0.06*L*s*s*vv+0.04*L*vv**2*math.sin(s*6+ph)
        return (s*w,y,z)
    return f

bm=bmesh.new()
ns=len(HF)
for i in range(0,ns,1):
    pt,T,B,N,a,b=HF[i]
    for side in (1,-1):
        if random.random()<0.12: continue
        lift=math.radians(random.uniform(5,40)); out=(B*side*math.cos(lift)+n*math.sin(lift)).normalized()
        base=pt+B*side*a*0.88
        L=random.uniform(3.6,5.6); M=frame_yz(out,n,base)@Matrix.Rotation(random.uniform(-0.25,0.25),4,'Z')
        grid(bm,petal_f(L,random.uniform(0.7,1.0),random.uniform(-0.12,0.18),0.25,i*7+side),3,6,M,0)
# fan of petals around both ends
for end,sgn in ((HF[0],-1),(HF[-1],1)):
    pt,T,B,N,a,b=end
    for k in range(9):
        ang=-math.pi/2+math.pi*k/8; out=(T*sgn*math.cos(ang)+B*math.sin(ang)).normalized()
        out=(out*0.9+n*0.25).normalized(); L=random.uniform(3.8,5.6)
        grid(bm,petal_f(L,random.uniform(0.75,1.0),random.uniform(-0.1,0.15),0.3,k*31+sgn),3,6,frame_yz(out,n,pt+out*a*0.7),0)
obj_from_bm("Head_Petals",bm,[M_PETAL_W],subd=1)

# ---------------- ring of small sunflower heads ----------------
def small_head(name,pos,normal,size,seed):
    rr=random.Random(seed); bm=bmesh.new()
    M=frame_yz(normal.orthogonal(),normal,pos)
    bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=size,matrix=M@Matrix.Diagonal((1,1,0.42,1)))
    for f in bm.faces: f.material_index=0
    nr=rr.randint(10,15)
    for k in range(nr):
        ang=2*math.pi*k/nr+rr.uniform(-0.15,0.15)
        out=(M.to_3x3()@Vector((math.cos(ang),math.sin(ang),rr.uniform(0.05,0.35)))).normalized()
        L=size*rr.uniform(1.4,2.4)
        grid(bm,petal_f(L,size*0.55,rr.uniform(-0.25,0.25),0.4,seed*13+k),2,5,frame_yz(out,normal,pos+out*size*0.85),1)
    return obj_from_bm(name,bm,[M_DISK,M_PETAL_Y],subd=1)
k=0
for t,side in [(0.04,1),(0.2,1),(0.4,1),(0.6,1),(0.8,1),(0.97,1),(0.1,-1),(0.32,-1),(0.55,-1),(0.75,-1),(0.93,-1)]:
    i=int(t*(ns-1)); pt,T,B,N,a,b=HF[i]
    pos=pt+B*side*(a+3.6+random.uniform(-0.6,0.8))-n*random.uniform(0.2,1.0)
    nn=(n+B*side*0.45+Vector((random.uniform(-.2,.2),0,random.uniform(-.1,.2)))).normalized()
    small_head(f"SmallHead_{k+1:02d}",pos,nn,random.uniform(0.95,1.55),k*17); k+=1

# ---------------- branches ----------------
def branch(name,t,ctrl_rest,r0=0.55,r1=0.32):
    pt=stem_at(t)[0]
    ctrl=[pt]+[Vector(c) for c in ctrl_rest]
    return sweep(name,ctrl,16,10,lambda u:(r0+(r1-r0)*u,r0+(r1-r0)*u),lambda u:Vector((0,-1,0)),lambda u:0,M_STEM)[1]

# ---------------- toothed mouth pods (flytrap + teeth) ----------------
def mouth(name,pos,fwd,up,size,open_deg,seed):
    rr=random.Random(seed); A=frame_yz(fwd,up,pos)
    R=size; Wd=size*1.05; bul=size*0.45; th=size*0.07; half=math.radians(open_deg)/2
    def lobe(sign,inner):
        def f(u,v):
            s=u*2-1; e=Wd*max(0.0,1-s*s)**0.5
            x=R*s; y=e*v+size*0.05
            z=sign*(bul*math.sin(math.pi*v)*max(0,1-s*s)**0.6-(th if inner else 0))
            a=sign*half; return (x,y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a))
        return f
    def rot(sign,p):
        a=sign*half; return Vector((p.x,p.y*math.cos(a)-p.z*math.sin(a),p.y*math.sin(a)+p.z*math.cos(a)))
    bm=bmesh.new()
    for sign in (1,-1):
        grid(bm,lobe(sign,False),12,8,A,0)
        grid(bm,lobe(sign,True),12,8,A,1)
    ob=obj_from_bm(name,bm,[M_LOBE_OUT,M_LOBE_IN],subd=1)
    # spikes and teeth
    bs=bmesh.new(); bt=bmesh.new()
    for sign in (1,-1):
        for i in range(17):
            s=-0.92+1.84*i/16; e=Wd*max(0,1-s*s)**0.5
            rim=rot(sign,Vector((R*s,e+size*0.05,0)))
            d=rot(sign,Vector((s*0.7,0.7,sign*0.75)))
            cone_into(bs,A@rim,A.to_3x3()@d,size*0.07,size*rr.uniform(0.55,0.95),0)
        for i in range(11):
            s=-0.78+1.56*i/10; e=Wd*max(0,1-s*s)**0.5
            p=rot(sign,Vector((R*s,e*0.9+size*0.05,-sign*th*0.5)))
            d=rot(sign,Vector((0,0.25,-sign)))
            L=size*rr.uniform(0.22,0.38)*(1.25 if i in (2,8) else 1)
            cone_into(bt,A@p,A.to_3x3()@d,size*0.11,L,0,seg=5)
    obj_from_bm(name+"_Spikes",bs,[M_SPIKE],subd=0); obj_from_bm(name+"_Teeth",bt,[M_TOOTH],subd=1)
    # tongue-ish inner flesh blob
    sphere(name+"_Flesh",A@Vector((0,size*0.45,0)),size*0.32,M_LOBE_IN,scale=(1.6,1.0,0.55))
    return ob

b1=branch("Branch_MouthL",0.62,[(-5,-1.5,26),(-11,-2.5,29),(-14.5,-3.5,30.5)])
mouth("Mouth_L",Vector((-15.2,-4.4,31.2)),Vector((-0.55,-1,0.25)),Vector((0,0,1)),3.3,42,1)
b2=branch("Branch_MouthR",0.38,[(5,-1.2,15.5),(10.5,-2.5,17),(13.6,-3.6,18.6)])
mouth("Mouth_R",Vector((14.4,-4.6,19.2)),Vector((0.6,-1,0.1)),Vector((0.1,0,1)),3.0,55,2)
b3=branch("Branch_MouthS",0.8,[(5.5,-1.5,31.5),(9.5,-2.5,32.5),(11.8,-3.2,31.8)],0.4,0.25)
mouth("Mouth_S",Vector((12.6,-3.9,31.6)),Vector((0.75,-1,-0.15)),Vector((0,0,1)),1.9,30,3)

# ---------------- eye-studded fruit (hanging) ----------------
branch("Branch_Fruit",0.42,[(-4.5,-1.5,19.5),(-8.5,-3,19.5),(-11,-4.6,16.6)],0.45,0.3)
FC=Vector((-11.2,-5.0,12.0))
sphere("Fruit_Body",FC,3.1,M_FRUIT,scale=(1.0,1.0,1.3),seg=28,ring=20)
bm=bmesh.new()
for k in range(8):
    ang=random.uniform(0,2*math.pi); el=random.uniform(-0.95,0.1)
    d=Vector((math.cos(ang)*math.cos(el),math.sin(ang)*math.cos(el)-1.4,math.sin(el)*1.3)).normalized()
    c=FC+Vector((d.x*3.0,d.y*3.0,d.z*3.6)); r=random.uniform(0.75,1.25)
    bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=10,radius=r,matrix=Matrix.Translation(c))
    sphere(f"Pupil_{k+1}",c+d*r*0.9,r*0.34,M_PUPIL,scale=(1,1,1),seg=12,ring=8)
obj_from_bm("Fruit_EyeNodules",bm,[M_NODULE],subd=1)
# hairs
bm=bmesh.new()
for k in range(140):
    ang=random.uniform(0,2*math.pi); el=random.uniform(-1.1,0.9)
    d=Vector((math.cos(ang)*math.cos(el),math.sin(ang)*math.cos(el),math.sin(el))).normalized()
    p=FC+Vector((d.x*3.05,d.y*3.05,d.z*3.95)); tip=p+(d+Vector((random.uniform(-.4,.4),random.uniform(-.4,.4),random.uniform(-.3,.3)))).normalized()*random.uniform(0.45,0.9)
    side=d.orthogonal().normalized()*0.035
    vs=[bm.verts.new(p-side),bm.verts.new(p+side),bm.verts.new(tip+side*0.3),bm.verts.new(tip-side*0.3)]; bm.faces.new(vs)
obj_from_bm("Fruit_Hairs",bm,[M_HAIR],subd=0,smooth=False)
# sepals
bm=bmesh.new()
for k in range(9):
    ang=2*math.pi*k/9; out=Vector((math.cos(ang),math.sin(ang),-0.15)).normalized()
    grid(bm,petal_f(2.6,0.7,0.25,0,k),2,5,frame_yz(out,Vector((0,0,1)),FC+Vector((0,0,3.8))),0)
obj_from_bm("Fruit_Sepals",bm,[M_SEPAL],subd=1)

# ---------------- glass jar of polluted water ----------------
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=6.2,depth=11,location=(0,0,-3.5)); jar=bpy.context.object; jar.name="Jar_Glass"
bm=bmesh.new(); bm.from_mesh(jar.data)
top_f=[f for f in bm.faces if f.normal.z>0.9]; bmesh.ops.delete(bm,geom=top_f,context='FACES'); bm.to_mesh(jar.data); bm.free()
sol=jar.modifiers.new("Solid",'SOLIDIFY'); sol.thickness=0.3; jar.data.materials.append(M_GLASS)
for p in jar.data.polygons: p.use_smooth=True
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=5.85,depth=8.2,location=(0,0,-4.6)); w=bpy.context.object; w.name="Jar_PollutedWater"; w.data.materials.append(M_WATER)
bpy.ops.mesh.primitive_circle_add(vertices=48,radius=5.84,fill_type='NGON',location=(0,0,-0.48)); o=bpy.context.object; o.name="Jar_OilFilm"; o.data.materials.append(M_OIL)

# ---------------- export model ----------------
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/mutant_bloom.blend")
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=OUT+"/mutant_bloom.fbx",use_selection=True,apply_unit_scale=True,use_mesh_modifiers=True)

# ---------------- freak-show stage ----------------
wd=bpy.data.worlds.new("W"); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes["Background"].inputs[0].default_value=(0.003,0.002,0.004,1)
cur=mat("Curtain",(0.22,0.015,0.03),rough=0.9); nt=cur.node_tree; p=P(cur)
wv=nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value=0.9; wv.inputs["Distortion"].default_value=1.5
cr=nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color=(0.05,0.004,0.008,1); cr.color_ramp.elements[1].color=(0.30,0.02,0.04,1)
nt.links.new(wv.outputs["Fac"],cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"],p.inputs["Base Color"])
bpy.ops.mesh.primitive_plane_add(size=260,location=(0,34,30),rotation=(math.radians(90),0,math.radians(90))); bk=bpy.context.object; bk.data.materials.append(cur)
bk.rotation_euler=(math.radians(90),0,0)
wood=mat("StageWood",(0.12,0.06,0.03),rough=0.55)
bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=13,depth=2.2,location=(0,0,-10.1)); bpy.context.object.data.materials.append(wood)
bpy.ops.mesh.primitive_plane_add(size=300,location=(0,0,-11.2)); bpy.context.object.data.materials.append(mat("Floor",(0.02,0.015,0.015),rough=0.7))

aim=bpy.data.objects.new("Aim",None); col.objects.link(aim); aim.location=(0,0,21)
cd=bpy.data.cameras.new("Cam"); cam=bpy.data.objects.new("Cam",cd); col.objects.link(cam); sc.camera=cam
cam.location=(6,-92,27); cd.lens=50; cam.constraints.new('TRACK_TO').target=aim
def light(name,kind,loc,energy,color,size=None,spot=None):
    ld=bpy.data.lights.new(name,kind); ld.energy=energy; ld.color=color
    if size is not None: ld.shadow_soft_size=size
    if spot: ld.spot_size=math.radians(spot); ld.spot_blend=0.6
    ob=bpy.data.objects.new(name,ld); col.objects.link(ob); ob.location=loc; ob.constraints.new('TRACK_TO').target=aim; return ob
light("Spot_Key",'SPOT',(-14,-58,78),95000,(1.0,0.86,0.66),size=4,spot=42)
light("Rim_Purple",'AREA',(24,18,46),9000,(0.65,0.35,1.0)).data.size=30
light("Fill_Low",'AREA',(-30,-50,4),3500,(0.5,0.7,1.0)).data.size=40
light("Jar_Glow",'POINT',(0,-2,-6),400,(0.7,0.9,0.3),size=2)
sc.render.engine='CYCLES'; sc.cycles.samples=int(sys.argv[-2]) if sys.argv[-2].isdigit() else 64; sc.cycles.device='CPU'
try: sc.cycles.use_denoising=True
except Exception: pass
sc.render.resolution_x=900; sc.render.resolution_y=1200; sc.render.resolution_percentage=int(sys.argv[-3]) if sys.argv[-3].isdigit() else 100
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='PNG'
sc.render.filepath=OUT+"/mutant_raw.png"; bpy.ops.render.render(write_still=True)
# close-up: fused head + mouth
aim.location=(-4,-3,33); cam.location=(-10,-48,36); cd.lens=60
sc.render.resolution_x=1200; sc.render.resolution_y=900
sc.render.filepath=OUT+"/mutant_detail_raw.png"; bpy.ops.render.render(write_still=True)
