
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
M=1.5; ZS,ZP=18,10; GT=7.0; A=(ZS+ZP)*M/2+0.2; NP=6
R=26.5; WALL=3.0; ZPL=36.0; PLATE_T=4.0; BOSS=0.6
PIN=4.0; BORE=4.4; POSTS=7.0; ROOT_T=5.0; POST_H=ROOT_T+0.4
COL_A,COL_B=1.0,9.0; CAP_GAP=0.4
TAB_Z=ZPL+BOSS-8.9; SBC=5.35; TABH=27.8
STEM_AF,STEM_IN=18.0,13.0; CON_AF,CON_BORE,CON_L=12.6,8.6,24.0; SEG_L=95.0
BASE_H=40.0
PEG_R=R-1.6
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
    P[n]=to_obj(n,b); decimate(P[n],70000 if n.startswith("Plant") else 25000)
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
# ---------- small gear hub, big twisted petals ----------
sun=extrude("Sun_Gear",[gear_outline(ZS),circle(2.1,24)],GT)
boolean(sun,[box("x1",20.8,6.2,3.2,-0.2),cyl("x3",4.4,4.2,-0.2)],'DIFFERENCE'); parts["Sun_Gear"]=sun
def planet(name,collar):
    g=extrude(name,[gear_outline(ZP),circle(BORE/2,24)],GT)
    c=extrude(name+"c",[circle(5.6,40),circle(BORE/2,24)],collar+0.3,GT-0.3)
    p=extrude(name+"p",[rect(POSTS,POSTS),circle(BORE/2,24)],POST_H+0.3,GT+collar-0.3)
    return boolean(g,[c,p],'UNION')
parts["Planet_A_x3"]=planet("Planet_A_x3",COL_A); parts["Planet_B_x3"]=planet("Planet_B_x3",COL_B)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=12,radius=4.6,matrix=Matrix.Diagonal((1,1,0.85,1)))
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if not e.is_manifold])
cap=mesh_obj("Cap_x6",bm); boolean(cap,[cyl("ch",PIN/2-0.03,3.7,-0.1,seg=24)],'DIFFERENCE'); parts["Cap_x6"]=cap
PEGA=[math.radians(a) for a in (30,150,270)]
hole=[(-6.8,-6.8),(17.4,-6.8),(17.4,6.8),(-6.8,6.8)]          # servo top passes through
pl=extrude("Hub_Plate",[circle(R,96),hole]+[circle(1.6,20,PEG_R*math.cos(a),PEG_R*math.sin(a)) for a in PEGA],PLATE_T)
adds=[]
for i in range(NP):
    a=2*math.pi*i/NP; x,y=A*math.cos(a),A*math.sin(a); cl=COL_A if i%2==0 else COL_B
    L=BOSS+GT+cl+POST_H+3.9
    adds+=[cyl("b%d"%i,3.4,BOSS+0.3,PLATE_T-0.3,x,y,28),cyl("p%d"%i,PIN/2,L+0.3,PLATE_T-0.3,x,y,24)]
boolean(pl,adds,'UNION'); parts["Hub_Plate"]=pl
HC_H=ZPL-PLATE_T; SPIG=6.0
hc=extrude("Head_Cup",[circle(R,96),circle(R-WALL,96)],HC_H-3,3)
fl=extrude("hf",[circle(R,96),circle(SPIG+0.25,40),circle(3.5,20,0,-17)],3.3,0)
sl=extrude("hs",[circle(SPIG+3.0,40),circle(SPIG+0.25,40)],8.3,2.7)
po=[box("s1",4.5,14,TAB_Z-3+0.3,2.7,SBC-TABH/2,0),box("s2",4.5,14,TAB_Z-3+0.3,2.7,SBC+TABH/2,0)]
pg=[cyl("pg%d"%k,1.3,4.3,HC_H-0.3,PEG_R*math.cos(a),PEG_R*math.sin(a),20) for k,a in enumerate(PEGA)]
boolean(hc,[fl,sl]+po+pg,'UNION')
boolean(hc,[cyl("h1",0.9,9,TAB_Z-8,SBC-TABH/2,0,16),cyl("h2",0.9,9,TAB_Z-8,SBC+TABH/2,0,16)],'DIFFERENCE'); parts["Head_Cup"]=hc
# small floret dome glued on the sun gear (turns opposite to the petals)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=24,radius=12,matrix=Matrix.Diagonal((1,1,0.55,1)))
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if not e.is_manifold])
ga=math.pi*(3-math.sqrt(5))
for i in range(1,60):
    r=1.45*math.sqrt(i)
    if r>10.5: break
    a=i*ga; z=6.6*math.sqrt(max(0,1-(r/12)**2))
    bmesh.ops.create_uvsphere(bm,u_segments=8,v_segments=5,radius=1.15-0.3*r/10.5,matrix=Matrix.Translation((r*math.cos(a),r*math.sin(a),z-0.3)))
parts["Floret_Disk"]=mesh_obj("Floret_Disk",bm)
# big twisted petals, printed standing on the root block
BL_W,BL_H,HC=14.0,16.0,8.0
PET=[(80,26,2.2,0.16),(78,24,-2.6,-0.12),(80,27,2.0,-0.18),(76,25,-2.3,0.14),(80,26,2.5,0.10),(78,24,-2.1,-0.16)]
def petal(k,p):
    L,W,tw,lean=p; name="Petal_%d"%(k+1); bm=bmesh.new(); N=80; S=16; T=2.4; rings=[]
    for i in range(N+1):
        u=i/N; z=14+L*u
        x=L*(lean*u*u)+2.5*math.sin(math.pi*u)*(1 if lean>0 else -1)
        w=(6.5+(W/2-6.5)*math.sin(math.pi*min(u/0.45,1)*0.5))*(1-u**2.4)+0.5
        th=tw*u**1.6; tt=T*0.5 if u<0.97 else 0.5
        ring=[]
        for j in range(S):
            a=2*math.pi*j/S; cx=math.copysign(abs(math.cos(a))**0.3,math.cos(a))*w; cy=math.copysign(abs(math.sin(a))**0.3,math.sin(a))*tt
            ring.append(bm.verts.new((x+cx*math.cos(th)-cy*math.sin(th),cx*math.sin(th)+cy*math.cos(th),z)))
        rings.append(ring)
    for i in range(N):
        for j in range(S): bm.faces.new((rings[i][j],rings[i][(j+1)%S],rings[i+1][(j+1)%S],rings[i+1][j]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    ob=mesh_obj(name,bm)
    boolean(ob,[box(name+"b",BL_W,ROOT_T,BL_H)],'UNION')
    hb=bmesh.new(); s_=(POSTS+0.4)/2
    vs=[(-s_,HC-s_),(s_,HC-s_),(s_,HC+s_),(-s_,HC+s_)]
    top=[hb.verts.new((x,ROOT_T,z)) for x,z in vs]; bot=[hb.verts.new((x,-ROOT_T,z)) for x,z in vs]
    hb.faces.new(top); hb.faces.new(list(reversed(bot)))
    for j in range(4): hb.faces.new((bot[j],bot[(j+1)%4],top[(j+1)%4],top[j]))
    bmesh.ops.recalc_face_normals(hb,faces=hb.faces[:])
    boolean(ob,[mesh_obj(name+"h",hb)],'DIFFERENCE'); return ob
for k,p in enumerate(PET): parts["Petal_%d"%(k+1)]=petal(k,p)
# ---------- wide base cup (98 mm) ----------
PR=46.0
bc=extrude("Base_Cup",[circle(49,128),circle(45,128)],30-3,3)
boolean(bc,[cyl("bf",49,3.3,0,seg=128),extrude("lip",[circle(49,128),circle(PR+0.4,128)],3.0,30)],'UNION')
boolean(bc,[box("usb",14,10,10,-1,0,47),box("wire",8,8,6,29,0,47)],'DIFFERENCE'); parts["Base_Cup"]=bc
def check(o):
    bm=bmesh.new(); bm.from_mesh(o.data); nm=sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    d=o.dimensions; return dict(nm=nm,mm=[round(d.x),round(d.y),round(d.z)])
report={k:check(o) for k,o in parts.items()}
def place(src,mat,name):
    o=D.objects.new(name,src.data); o.matrix_world=mat; AS.objects.link(o); return o
place(parts["Base_Cup"],Matrix.Translation((0,0,-30)),"a_basecup")
for n in ("Plant_1_Base","Plant_2_Middle","Plant_3_Top","Frond_L","Frond_R"): place(parts[n],Matrix(),"a_"+n)
zx=Vector((1,0,0)); zz=HN.normalized(); zy=zz.cross(zx).normalized()
Hm=Matrix.Translation(NECK_END*K)@Matrix(((zx.x,zy.x,zz.x,0),(zx.y,zy.y,zz.y,0),(zx.z,zy.z,zz.z,0),(0,0,0,1)))
place(parts["Head_Cup"],Hm,"a_cup"); place(parts["Hub_Plate"],Hm@Matrix.Translation((0,0,ZPL-PLATE_T)),"a_plate")
place(parts["Sun_Gear"],Hm@Matrix.Translation((0,0,ZPL+BOSS)),"a_sun")
place(parts["Floret_Disk"],Hm@Matrix.Translation((0,0,ZPL+BOSS+GT+0.2)),"a_disk")
PETALS=[]
for i in range(NP):
    a=2*math.pi*i/NP; c,s=math.cos(a),math.sin(a); cl=COL_A if i%2==0 else COL_B
    place(parts["Planet_A_x3" if i%2==0 else "Planet_B_x3"],Hm@Matrix.Translation((A*c,A*s,ZPL+BOSS))@Matrix.Rotation(a,4,'Z'),"a_planet%d"%i)
    zr=ZPL+BOSS+GT+cl+ROOT_T/2
    Rm=Matrix(((-s,0,c,0),(c,0,s,0),(0,1,0,0),(0,0,0,1)))
    Mp=Matrix.Translation((A*c,A*s,zr))@Rm@Matrix.Translation((0,0,-HC))
    po=place(parts["Petal_%d"%(i+1)],Hm@Mp,"a_petal%d"%i)
    place(parts["Cap_x6"],Hm@Matrix.Translation((A*c,A*s,ZPL+BOSS+GT+cl+POST_H+CAP_GAP)),"a_cap%d"%i)
    PETALS.append((po,Hm,Mp,Vector((A*c,A*s,0)),i%2))
