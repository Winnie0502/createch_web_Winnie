import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
OUT=sys.argv[-1]; SAMPLES=int(sys.argv[-2]); PCT=int(sys.argv[-3])
INSIDE_BLENDER_UI = False
random.seed(31)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; col=sc.collection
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

# ---------- HEAD: fused daisy with a cup of slender petals ----------
right=Vector((1,0,0)); upip=HN.cross(right).normalized()
top=sp(1.0)
bm=bmesh.new(); sph(bm,H-HN*1.6,1.7,sc=(1,1,0.8)); mk("Calyx",bm,M_PORC)
bm,_=tube_bm(catmull([top-Vector((0,0,1.5)),top,(top+H-HN*1.6)/2,H-HN*1.4],12),lambda t:(0.95,0.95),nring=14); mk("Neck",bm,M_PORC)
xs=[-6.0,-3.6,-1.2,1.2,3.6,6.0]
dsp=catmull([H+HN*0.2+right*x+upip*(1.7*math.sin(x*0.5+0.3)) for x in xs],60)
bm,DF=tube_bm(dsp,lambda t:(1.75*max(0.5,math.sin(math.pi*t)**0.35),1.0*max(0.5,math.sin(math.pi*t)**0.35)),up=HN,nring=20)
for i in range(1,60,1):
    pt,T,B,N,a,b=DF[i]; nn=N if N.dot(HN)>0 else -N
    for s in (-0.66,-0.33,0.0,0.33,0.66):
        sph(bm,pt+nn*b*(0.9-0.25*abs(s))+B*a*s*0.95,0.2,seg=8,ring=6)
mk("Head_FusedDisk",bm,M_FLOR)
def petal_f(L,W,curl,seed):
    rr=random.Random(seed); ph=rr.uniform(0,6)
    def f(u,v):
        s=u*2-1
        w=W*0.5*(0.35+0.65*math.sin(min(1,v*1.0)*math.pi*0.62)**0.5)*(1-0.15*v)
        y=L*v
        z=0.05*L*(s*s)*v-curl*L*max(0,v-0.55)**2+0.02*L*v*v*math.sin(s*4+ph)
        return (s*w,y,z)
    return f
bm=bmesh.new(); last=None
for i in range(0,61):
    pt,T,B,N,a,b=DF[i]
    if last is not None and (pt-last).length<0.62: continue
    last=pt
    for side in (1,-1):
        lift=math.radians(random.uniform(24,34)); out=(B*side*math.cos(lift)+HN*math.sin(lift)).normalized()
        grid(bm,petal_f(random.uniform(4.4,5.4),random.uniform(0.95,1.15),random.uniform(0.15,0.3),i*7+side),4,10,frame_yz(out,HN,pt+B*side*a*0.7))
for idx,sg in ((0,-1),(60,1)):
    pt,T,B,N,a,b=DF[idx]
    for k in range(7):
        ang=-math.pi/2+math.pi*(k+0.5)/7; out=(T*sg*math.cos(ang)+B*math.sin(ang)).normalized(); out=(out*0.88+HN*0.45).normalized()
        grid(bm,petal_f(random.uniform(4.4,5.2),1.05,0.2,k*11+sg),4,10,frame_yz(out,HN,pt+out*a*0.5))
mk("Head_Petals",bm,M_PET,solid=0.34)
# small mutated sunflowers tucked UNDER the daisy, on short stalks from the calyx
def sunflower(name,pos,normal,size,seed,src):
    rr=random.Random(seed); bm=bmesh.new()
    Mx=frame_yz(normal.orthogonal(),normal,pos)
    v=sph(bm,Vector((0,0,0)),size,sc=(1,1,0.5),seg=18,ring=10); bmesh.ops.transform(bm,matrix=Mx,verts=v)
    for f in bm.faces: f.material_index=0
    for k in range(12):
        ang=2*math.pi*k/12+rr.uniform(-0.1,0.1)
        out=(Mx.to_3x3()@Vector((math.cos(ang),math.sin(ang),0.25))).normalized()
        grid(bm,petal_f(size*rr.uniform(1.4,1.8),size*0.75,0.15,seed*13+k),3,6,frame_yz(out,normal,pos+out*size*0.8),1)
    mk(name,bm,[M_SUN,M_PINK],solid=0.33)
    bm,_=tube_bm(catmull([src,(src+pos)/2-HN*0.4,pos-normal*size*0.3],12),lambda t:(0.42,0.42),up=HN); mk(name+"_Stalk",bm,M_PORC)
cal=H-HN*1.6
for k,(deg,dist,sz) in enumerate([(-150,4.6,1.0),(-35,4.4,0.9),(150,4.8,1.1),(40,4.2,0.85)]):
    a=math.radians(deg); d=(right*math.cos(a)+upip*math.sin(a)).normalized()
    pos=cal+d*dist-HN*1.3; nn=(HN*0.55+d*0.6+Vector((0,-0.5,0))).normalized()
    sunflower(f"Sun_{k}",pos,nn,sz,k*17,cal)

bpy.ops.wm.save_as_mainfile(filepath=OUT+"/p2_model.blend")

# ---------- render (art look) ----------
wd=bpy.data.worlds.new("W"); sc.world=wd; wd.use_nodes=True; bg=wd.node_tree.nodes["Background"]; bg.inputs[0].default_value=(0,0,0,1); bg.inputs[1].default_value=0
aim=bpy.data.objects.new("Aim",None); col.objects.link(aim); aim.location=(0,0,19)
cd=bpy.data.cameras.new("Cam"); cam=bpy.data.objects.new("Cam",cd); col.objects.link(cam); sc.camera=cam
cam.location=(6,-70,23); cd.lens=50; cam.constraints.new('TRACK_TO').target=aim
def light(name,loc,energy,color,size):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.color=color; ld.size=size
    ob=bpy.data.objects.new(name,ld); col.objects.link(ob); ob.location=loc; ob.constraints.new('TRACK_TO').target=aim; return ob
L=[light("Key",(-26,-52,52),11000,(1.0,0.95,0.9),30),light("RimRed",(22,22,30),6000,(1.0,0.12,0.12),22),
   light("RimCool",(-26,26,38),3000,(0.6,0.72,1.0),20),light("Top",(0,-6,70),2200,(1,1,1),18),light("Under",(0,-26,-4),700,(1.0,0.3,0.3),26)]
c=sc.cycles; c.samples=SAMPLES; c.max_bounces=16; c.transmission_bounces=14
try: c.use_denoising=True
except Exception: pass
sc.render.engine='CYCLES'; sc.render.resolution_x=1080; sc.render.resolution_y=1350; sc.render.resolution_percentage=PCT
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.render.filepath=OUT+"/p2_art_raw.png"; bpy.ops.render.render(write_still=True)
sc.view_layers[0].material_override=M_PLA
bg.inputs[0].default_value=(0.16,0.16,0.17,1); bg.inputs[1].default_value=1.0
for l in L: l.data.color=(1,1,1)
L[1].data.energy=2000; L[4].data.energy=250; c.samples=max(16,SAMPLES//3)
sc.render.filepath=OUT+"/p2_white_raw.png"; bpy.ops.render.render(write_still=True)
