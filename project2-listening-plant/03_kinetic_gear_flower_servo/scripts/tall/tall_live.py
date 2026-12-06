import bpy, os
EXPORT_DIR=os.path.join(os.path.dirname(bpy.data.filepath),"tall_gear_flower_stl")

import bpy, bmesh, math, os
from mathutils import Vector, Matrix
D=bpy.data
EXPORT_DIR=globals().get("EXPORT_DIR")
PC="Tall Gear Flower (print parts)"; AC="Tall Gear Flower (assembled)"
def newcoll(n):
    c=D.collections.get(n)
    if c:
        for o in list(c.objects):
            me=o.data; D.objects.remove(o,do_unlink=True)
            if me and me.users==0: D.meshes.remove(me)
    else:
        c=D.collections.new(n); bpy.context.scene.collection.children.link(c)
    return c
C=newcoll(PC); AS=newcoll(AC)
# ---------- sizes (mm) ----------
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
parts={}
# ================= HEAD =================
sun=extrude("Sun_Gear",[gear_outline(ZS),circle(3.1,32)],GT)
boolean(sun,[box("x1",36,7.6,3.2,-0.2),box("x2",7.6,36,3.2,-0.2),cyl("x3",4.6,4.2,-0.2)],'DIFFERENCE'); parts["Sun_Gear"]=sun
def planet(name,collar):
    g=extrude(name,[gear_outline(ZP),circle(BORE/2,32)],GT)
    c=extrude(name+"c",[circle(7.5,48),circle(BORE/2,32)],collar+0.3,GT-0.3)
    p=extrude(name+"p",[[(math.cos(math.pi/4+k*math.pi/2)*POSTS/math.sqrt(2),math.sin(math.pi/4+k*math.pi/2)*POSTS/math.sqrt(2)) for k in range(4)],circle(BORE/2,32)],POST_H+0.3,GT+collar-0.3)
    return boolean(g,[c,p],'UNION')
parts["Planet_A_x4"]=planet("Planet_A_x4",COL_A); parts["Planet_B_x4"]=planet("Planet_B_x4",COL_B)
cap=extrude("Cap_x8",[circle(6,40)],2.0)
boolean(cap,[cyl("cb",4.6,4.3,1.7,seg=40)],'UNION'); boolean(cap,[cyl("ch",PIN/2-0.05,3.7,2.4,seg=32)],'DIFFERENCE'); parts["Cap_x8"]=cap
PEGA=[math.radians(a) for a in (22.5,157.5,292.5)]
pl=extrude("Hub_Plate",[circle(R,128),circle(20,64)]+[circle(1.6,20,PEG_R*math.cos(a),PEG_R*math.sin(a)) for a in PEGA],PLATE_T)
adds=[]
for i in range(NP):
    a=2*math.pi*i/NP; x,y=A*math.cos(a),A*math.sin(a); col=COL_A if i%2==0 else COL_B
    L=BOSS+GT+col+POST_H+3.9
    adds+=[cyl("b%d"%i,4.8,BOSS+0.3,PLATE_T-0.3,x,y,32),cyl("p%d"%i,PIN/2,L+0.3,PLATE_T-0.3,x,y,28)]
boolean(pl,adds,'UNION'); parts["Hub_Plate"]=pl
HC_H=ZPL-PLATE_T
hc=extrude("Head_Cup",[circle(R,128),circle(R-WALL,128)],HC_H-3,3)
fl=extrude("hf",[circle(R,128),hexagon(STEM_IN)],3.3,0)
sl=extrude("hs",[hexagon(19.5),hexagon(STEM_IN)],8.3,2.7)
po=[box("s1",4.5,14,TAB_Z-3+0.3,2.7,SBC-TABH/2,0),box("s2",4.5,14,TAB_Z-3+0.3,2.7,SBC+TABH/2,0)]
pg=[cyl("pg%d"%k,1.3,4.3,HC_H-0.3,PEG_R*math.cos(a),PEG_R*math.sin(a),20) for k,a in enumerate(PEGA)]
boolean(hc,[fl,sl]+po+pg,'UNION')
boolean(hc,[cyl("h1",0.9,9,TAB_Z-8,SBC-TABH/2,0,16),cyl("h2",0.9,9,TAB_Z-8,SBC+TABH/2,0,16)],'DIFFERENCE'); parts["Head_Cup"]=hc
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=32,radius=20,matrix=Matrix.Diagonal((1,1,0.5,1)))
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if not e.is_manifold])
for v in bm.verts:
    r=math.hypot(v.co.x,v.co.y)
    if v.co.z>0.5:
        v.co.z+=0.7*math.sin(r*1.3)*(1 if r>7 else 0)
        if r<7: v.co.z-=(7-r)*0.6
parts["Centre_Eye"]=mesh_obj("Centre_Eye",bm)
# ---------- twisted ribbon petals (print standing on the root) ----------
PET=[dict(L=66,w=16,tw=2.6,lean=0.30,sw=1),dict(L=72,w=14,tw=-3.4,lean=-0.22,sw=-1),dict(L=60,w=17,tw=3.2,lean=-0.30,sw=1),dict(L=70,w=13,tw=-2.4,lean=0.25,sw=1),
     dict(L=64,w=15,tw=3.8,lean=0.18,sw=-1),dict(L=74,w=13,tw=-2.9,lean=-0.28,sw=1),dict(L=62,w=16,tw=2.2,lean=0.32,sw=-1),dict(L=68,w=14,tw=-3.6,lean=-0.18,sw=1)]
BL_W,BL_H=22.0,22.0
def petal(k,p):
    name="Petal_%d"%(k+1); bm=bmesh.new(); N=70; S=16; T=2.4; rings=[]
    for i in range(N+1):
        u=i/N; z=20+p["L"]*u
        x=p["L"]*(p["lean"]*u*u+0.06*p["sw"]*math.sin(math.pi*u*1.6))
        w=(18*(1-u)**0.5*(1-u)+p["w"]*math.sin(math.pi*min(u/0.55,1)*0.5)*(1-u**2.2))*0.5+0.4
        w=max(w,0.9) if u<1 else 0.6
        th=p["tw"]*u**1.25; tt=T*0.5 if u<0.97 else 0.5
        ring=[]
        for j in range(S):
            a=2*math.pi*j/S; cx=math.copysign(abs(math.cos(a))**0.35,math.cos(a))*w; cy=math.copysign(abs(math.sin(a))**0.35,math.sin(a))*tt
            ring.append(bm.verts.new((x+cx*math.cos(th)-cy*math.sin(th),cx*math.sin(th)+cy*math.cos(th),z)))
        rings.append(ring)
    for i in range(N):
        for j in range(S): bm.faces.new((rings[i][j],rings[i][(j+1)%S],rings[i+1][(j+1)%S],rings[i+1][j]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    ob=mesh_obj(name,bm)
    blk=box(name+"b",BL_W,ROOT_T,BL_H)
    boolean(ob,[blk],'UNION')
    # diamond hole along Y: square rotated 45 in XZ
    hs=POSTS+0.4; d=hs/math.sqrt(2)
    hb=bmesh.new()
    vs=[(0,11-d),(d,11),(0,11+d),(-d,11)]
    top=[hb.verts.new((x,ROOT_T,z)) for x,z in vs]; bot=[hb.verts.new((x,-ROOT_T,z)) for x,z in vs]
    hb.faces.new(top); hb.faces.new(list(reversed(bot)))
    for j in range(4): hb.faces.new((bot[j],bot[(j+1)%4],top[(j+1)%4],top[j]))
    bmesh.ops.recalc_face_normals(hb,faces=hb.faces[:])
    hole=mesh_obj(name+"hole",hb)
    boolean(ob,[hole],'DIFFERENCE')
    return ob
for k,p in enumerate(PET): parts["Petal_%d"%(k+1)]=petal(k,p)
# ================= STEM =================
seg,_=hex_pipe("Stem_Segment_x2",[Vector((x,0,0)) for x in (0,SEG_L)],STEM_AF,STEM_IN); parts["Stem_Segment_x2"]=seg
NV,NR,NH=35.0,25.0,14.0
npath=[Vector((0,0,0)),Vector((NV,0,0))]
for k in range(1,25):
    a=math.pi/2*k/24; npath.append(Vector((NV+NR*math.sin(a),NR-NR*math.cos(a),0)))
npath.append(Vector((NV+NR,NR+NH,0)))
neck,_=hex_pipe("Neck",npath,STEM_AF,STEM_IN); parts["Neck"]=neck
con=extrude("Connector_x3",[hexagon(CON_AF),circle(CON_BORE/2,32)],CON_L); parts["Connector_x3"]=con
# ================= BASE =================
bc=extrude("Base_Cup",[circle(R,128),circle(R-WALL,128)],BASE_H-3,3)
bf=cyl("bf",R,3.3,0,seg=128)
bs=extrude("bs",[hexagon(25.0),hexagon(STEM_AF+0.5)],BASE_H-2.7,2.7)
BPEG=[math.radians(a) for a in (0,120,240)]
bp=[cyl("bp%d"%k,1.3,4.3,BASE_H-0.3,PEG_R*math.cos(a),PEG_R*math.sin(a),20) for k,a in enumerate(BPEG)]
boolean(bc,[bf,bs]+bp,'UNION')
boolean(bc,[box("slot",10,8,9,3,12.5,0),box("usb",14,10,10,-1,0,R-1.5)],'DIFFERENCE'); parts["Base_Cup"]=bc
NL=10; SLOT_R=33.0
slots=[]
for k in range(NL):
    a=2*math.pi*k/NL+math.pi/NL; c,s=math.cos(a),math.sin(a)
    pts=[(SLOT_R*c+dx*c-dy*s, SLOT_R*s+dx*s+dy*c) for dx,dy in ((-7.2,-1.45),(7.2,-1.45),(7.2,1.45),(-7.2,1.45))]
    slots.append(pts)
lid=extrude("Leaf_Ring_Lid",[circle(R,128),hexagon(25.5)]+[circle(1.6,20,PEG_R*math.cos(a),PEG_R*math.sin(a)) for a in BPEG],3.0)
boolean(lid,[extrude("sl%d"%k,[sp],4.0,-0.5) for k,sp in enumerate(slots)],'DIFFERENCE')
parts["Leaf_Ring_Lid"]=lid
LEAVES=[[[-11.7,16.3],[-7.2,15.6],[-7.0,15.7],[-6.8,15.9],[-7.2,21.2],[-7.7,24.2],[-8.7,27.5],[-10.3,31.1],[-5.9,29.9],[-5.7,30.0],[-5.5,30.2],[-4.1,35.2],[-3.6,38.6],[-3.6,41.8],[-4.3,45.4],[0.3,43.5],[0.7,43.7],[3.3,47.6],[4.8,50.6],[5.6,53.4],[5.8,55.3],[5.8,56.7],[10.0,54.4],[10.4,54.4],[14.4,57.9],[15.5,59.1],[16.5,60.3],[17.4,61.7],[17.8,62.8],[18.4,64.5],[18.6,65.9],[22.6,62.7],[22.9,62.6],[26.3,64.2],[28.1,65.3],[29.8,66.5],[30.9,67.6],[32.7,66.4],[36.5,67.1],[40.8,69.7],[37.3,66.2],[34.6,59.9],[34.6,59.6],[37.7,55.6],[36.6,55.5],[35.1,55.0],[33.9,54.4],[32.9,53.5],[32.0,52.4],[31.3,51.3],[29.9,48.0],[30.0,47.6],[33.8,43.9],[32.7,43.8],[31.2,43.3],[29.9,42.7],[28.9,41.8],[28.0,40.9],[27.4,39.7],[25.9,36.3],[26.1,35.9],[30.0,33.0],[28.8,32.8],[27.3,32.3],[26.3,31.8],[25.2,31.0],[24.3,30.1],[23.5,29.1],[21.9,26.0],[21.9,25.7],[22.0,25.5],[26.4,23.1],[25.0,22.8],[23.2,22.2],[20.8,21.0],[19.7,20.1],[18.7,19.0],[16.2,15.7],[16.2,15.4],[16.4,15.2],[20.5,13.4],[16.9,12.3],[15.1,11.5],[13.6,10.5],[11.8,9.1],[9.8,7.3],[5.8,3.2],[5.7,3.0],[5.8,2.7],[6.8,2.2],[6.5,0.5],[6.5,-6.0],[-6.5,-6.0],[-6.5,1.5],[-6.2,1.6],[-6.1,1.8],[-5.6,4.6],[-4.4,4.7],[-4.2,4.9],[-4.2,5.2],[-5.1,7.6],[-6.1,11.0],[-8.5,12.1]],[[-8.3,18.8],[-4.5,17.5],[-4.0,17.7],[-2.9,24.5],[-2.5,27.7],[-2.5,31.3],[-2.8,34.6],[1.1,32.6],[1.6,32.7],[5.1,37.9],[6.6,40.6],[7.9,43.6],[8.7,47.1],[12.4,44.3],[12.8,44.3],[17.6,47.6],[20.3,49.8],[22.3,52.2],[23.1,53.5],[23.9,55.1],[27.1,51.4],[27.4,51.3],[33.9,53.2],[36.1,54.2],[37.7,55.1],[39.0,53.4],[39.3,53.3],[42.7,53.2],[47.5,54.8],[43.2,52.1],[39.2,46.4],[39.2,46.0],[41.3,41.6],[40.0,41.6],[38.7,41.4],[37.6,40.9],[36.2,40.1],[35.0,39.1],[34.0,37.9],[31.9,34.6],[32.0,34.2],[34.8,30.4],[33.4,30.3],[32.2,30.0],[31.1,29.6],[29.8,28.8],[28.9,28.0],[27.9,26.9],[25.8,23.7],[25.8,23.3],[29.2,20.2],[27.6,20.1],[26.3,19.7],[25.0,19.3],[23.9,18.7],[21.7,17.1],[18.9,13.9],[18.8,13.6],[18.9,13.4],[22.4,11.1],[20.6,10.8],[18.4,10.3],[16.9,9.7],[15.2,8.9],[12.8,7.4],[5.8,2.1],[5.7,1.9],[5.8,1.6],[6.5,1.5],[6.6,1.1],[6.9,0.9],[6.5,-0.4],[6.5,-6.0],[-6.5,-6.0],[-6.5,1.5],[-6.2,1.5],[-6.0,1.8],[-5.0,5.0],[-3.6,4.9],[-3.3,5.0],[-3.2,5.3],[-3.9,8.0],[-4.2,10.6],[-5.4,11.6],[-6.8,15.4]],[[-11.5,14.3],[-7.9,14.3],[-7.6,14.4],[-7.5,14.6],[-8.3,20.2],[-8.9,23.1],[-9.8,26.1],[-11.3,29.2],[-7.4,28.8],[-7.0,29.0],[-5.9,34.0],[-5.5,37.2],[-5.5,40.2],[-6.2,43.3],[-2.1,42.3],[-1.7,42.5],[0.9,47.0],[2.2,49.9],[2.8,52.6],[2.9,55.6],[6.9,54.0],[7.2,54.0],[10.1,56.8],[11.5,58.4],[12.8,60.2],[13.7,61.7],[15.5,61.0],[15.8,61.0],[18.4,62.6],[21.8,66.3],[19.4,61.9],[18.9,58.3],[18.4,55.5],[18.6,55.1],[22.1,52.6],[21.0,51.9],[20.0,51.1],[19.1,50.3],[18.3,49.0],[17.7,47.6],[17.2,46.0],[16.6,42.3],[16.8,42.0],[20.5,40.0],[19.4,39.3],[18.4,38.5],[17.5,37.6],[16.7,36.3],[15.7,33.9],[14.9,30.1],[15.1,29.7],[18.8,28.2],[17.6,27.5],[16.5,26.7],[14.8,24.8],[13.4,22.4],[11.9,18.5],[11.9,18.2],[12.1,18.0],[15.8,17.0],[13.0,15.2],[11.8,14.2],[10.5,12.9],[8.6,10.4],[4.3,3.5],[4.3,3.2],[4.5,3.0],[6.4,2.6],[6.5,-6.0],[-6.5,-6.0],[-6.5,1.5],[-6.2,1.8],[-6.2,3.2],[-4.2,3.5],[-4.0,3.7],[-3.9,3.9],[-5.0,6.2],[-5.9,8.3],[-7.2,8.9],[-9.3,11.8]],[[-11.2,14.7],[-6.6,13.6],[-6.4,13.7],[-6.2,13.9],[-6.5,18.1],[-7.2,21.3],[-8.4,24.8],[-10.2,28.2],[-5.3,26.4],[-4.9,26.5],[-3.8,30.5],[-3.4,33.6],[-3.5,35.6],[-3.7,37.1],[-4.6,40.5],[0.3,37.8],[0.7,37.9],[2.8,40.9],[4.0,43.4],[4.5,45.2],[4.7,46.6],[4.7,49.7],[8.8,46.6],[9.3,46.6],[12.6,49.2],[13.7,50.4],[14.4,51.3],[15.3,52.8],[15.7,54.0],[16.3,56.9],[20.1,53.0],[20.5,52.9],[24.4,54.5],[25.7,55.3],[26.5,56.0],[27.6,57.2],[28.3,58.2],[28.8,59.4],[29.3,60.8],[32.6,56.1],[32.8,55.9],[36.9,56.5],[38.4,56.9],[39.7,57.6],[40.9,56.1],[44.7,55.5],[49.6,56.7],[45.1,54.4],[41.7,49.9],[41.7,49.6],[43.6,44.4],[42.6,44.9],[41.5,45.1],[40.6,45.1],[39.3,44.8],[38.6,44.4],[37.6,43.6],[36.8,42.6],[35.7,41.0],[35.7,40.5],[38.3,36.0],[37.2,36.4],[36.1,36.5],[35.2,36.5],[34.1,36.1],[33.4,35.7],[32.5,34.9],[31.1,32.7],[31.2,32.3],[34.8,27.9],[33.5,28.3],[32.3,28.4],[31.3,28.4],[30.1,28.1],[29.3,27.8],[28.5,27.1],[27.7,26.2],[26.9,24.9],[27.0,24.4],[31.0,20.8],[28.3,21.1],[27.1,21.1],[25.8,20.7],[25.0,20.3],[24.0,19.7],[22.2,17.6],[22.2,17.4],[22.3,17.2],[26.4,14.4],[23.4,14.4],[22.1,14.3],[20.6,13.8],[18.5,12.7],[16.5,11.0],[16.5,10.7],[16.6,10.5],[21.3,8.1],[19.4,8.1],[16.9,7.9],[15.4,7.6],[13.5,7.0],[10.6,5.7],[6.2,2.4],[6.2,2.0],[6.9,1.5],[6.5,-0.0],[6.5,-6.0],[-6.5,-6.0],[-6.5,1.5],[-6.2,1.6],[-6.1,1.8],[-5.3,4.8],[-4.4,5.0],[-4.2,5.4],[-5.0,7.8],[-5.9,11.2],[-9.8,13.1]],[[-11.9,18.1],[-7.8,17.5],[-7.5,17.6],[-7.4,17.8],[-6.6,28.9],[-6.8,32.4],[-7.2,35.6],[-2.9,34.0],[-2.5,34.1],[1.4,40.1],[3.2,43.1],[4.4,46.0],[5.2,49.2],[9.2,46.6],[9.6,46.6],[16.6,51.2],[18.5,52.7],[19.9,54.2],[21.9,52.6],[22.2,52.5],[25.2,53.1],[29.3,55.8],[25.9,52.1],[24.9,49.4],[24.9,48.8],[23.4,44.9],[23.5,44.6],[26.9,40.9],[25.5,40.4],[24.3,39.7],[23.3,38.9],[22.4,37.8],[21.7,36.7],[21.0,35.2],[19.7,30.9],[19.8,30.5],[23.7,27.8],[22.2,27.2],[21.0,26.5],[19.9,25.7],[19.0,24.7],[17.4,22.3],[15.7,18.5],[15.9,18.1],[19.9,16.3],[18.2,15.7],[16.6,14.8],[15.2,13.9],[13.7,12.7],[11.8,10.8],[7.5,5.7],[4.9,2.9],[4.8,2.6],[5.0,2.3],[6.5,1.9],[6.5,-6.0],[-6.5,-6.0],[-6.5,1.5],[-6.2,1.8],[-6.0,3.4],[-4.3,3.5],[-4.1,3.7],[-4.0,4.0],[-5.1,6.1],[-5.9,8.2],[-6.7,8.8],[-9.4,14.0]]]
for k,lp in enumerate(LEAVES):
    parts["Leaf_%d_x2"%(k+1)]=extrude("Leaf_%d_x2"%(k+1),[[tuple(p) for p in lp]],2.4)
# ================= checks =================
def check(o):
    bm=bmesh.new(); bm.from_mesh(o.data); nm=sum(1 for e in bm.edges if not e.is_manifold); v=bm.calc_volume(); bm.free()
    d=o.dimensions; return dict(nm=nm,cm3=round(abs(v)/1000,1),mm=[round(d.x),round(d.y),round(d.z)])
report={k:check(o) for k,o in parts.items()}
if EXPORT_DIR:
    os.makedirs(EXPORT_DIR,exist_ok=True)
    for k,o in parts.items():
        for x in bpy.context.view_layer.objects: x.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active=o
        bpy.ops.wm.stl_export(filepath=os.path.join(EXPORT_DIR,k+".stl"),export_selected_objects=True,global_scale=1.0)
# ================= assembled view =================
def place(src,mat,name):
    o=D.objects.new(name,src.data); o.matrix_world=mat; AS.objects.link(o); return o
Rx=Matrix.Rotation(math.pi/2,4,'X')
place(parts["Base_Cup"],Matrix(),"a_base"); place(parts["Leaf_Ring_Lid"],Matrix.Translation((0,0,BASE_H)),"a_lid")
for k in range(NL):
    a=2*math.pi*k/NL+math.pi/NL
    place(parts["Leaf_%d_x2"%(k%5+1)],Matrix.Translation((SLOT_R*math.cos(a),SLOT_R*math.sin(a),BASE_H+3-6))@Matrix.Rotation(a,4,'Z')@Rx@Matrix.Translation((0,0,-1.2)),"a_leaf%d"%k)
hr=STEM_AF/math.sqrt(3)
def vstem(src,z0,name):   # pipe built along +X lying flat; stand it up along +Z, centred on the axis
    o=place(src,Matrix.Translation((0,0,z0))@Matrix.Rotation(-math.pi/2,4,'Y')@Matrix.Translation((0,0,-hr)),name); return o
vstem(parts["Stem_Segment_x2"],3,"a_seg1"); vstem(parts["Stem_Segment_x2"],3+SEG_L+1,"a_seg2")
zt=3+2*SEG_L+2
# neck: path in XY (x up the stem, y toward the front) -> world: x->z, y->-y
nm=Matrix(((0,0,0,0),(0,-1,0,0),(1,0,0,zt),(0,0,0,1))); nm[0][2]=1; nm[0][3]=-hr*0
place(parts["Neck"],Matrix.Translation((0,0,0))@Matrix(((0,0,1,-hr),(0,-1,0,0),(1,0,0,zt),(0,0,0,1))),"a_neck")
for j,(z) in enumerate((3+SEG_L-12+0.5,3+2*SEG_L+1-11)):
    place(parts["Connector_x3"],Matrix.Translation((0,0,z)),"a_con%d"%j)
ZH=zt+NV+NR; YB=-(NR+NH)-1
H=Matrix.Translation((0,YB,ZH))@Rx
place(parts["Connector_x3"],Matrix.Translation((0,YB+12,ZH))@Rx,"a_con2")
place(parts["Head_Cup"],H,"a_cup"); place(parts["Hub_Plate"],H@Matrix.Translation((0,0,ZPL-PLATE_T)),"a_plate")
place(parts["Sun_Gear"],H@Matrix.Translation((0,0,ZPL+BOSS)),"a_sun"); place(parts["Centre_Eye"],H@Matrix.Translation((0,0,ZPL+BOSS+GT+0.2)),"a_eye")
PETALS=[]
for i in range(NP):
    a=2*math.pi*i/NP; c,s=math.cos(a),math.sin(a); col=COL_A if i%2==0 else COL_B
    base=Vector((A*c,A*s,ZPL+BOSS))
    place(parts["Planet_A_x4" if i%2==0 else "Planet_B_x4"],H@Matrix.Translation(base)@Matrix.Rotation(a,4,'Z'),"a_planet%d"%i)
    zr=ZPL+BOSS+GT+col+ROOT_T/2
    Rm=Matrix(((-s,0,c,0),(c,0,s,0),(0,1,0,0),(0,0,0,1)))
    Mp=Matrix.Translation((A*c,A*s,zr))@Rm@Matrix.Translation((0,0,-11))
    po=place(parts["Petal_%d"%(i+1)],H@Mp,"a_petal%d"%i)
    place(parts["Cap_x8"],H@Matrix.Translation((A*c,A*s,ZPL+BOSS+GT+col+POST_H+CAP_GAP+2.0))@Matrix.Rotation(math.pi,4,'X'),"a_cap%d"%i)
    PETALS.append((po,H,Mp,Vector((A*c,A*s,0)),i%2))
result_report=report

def _lc(lc):
    yield lc
    for ch in lc.children: yield from _lc(ch)
for lc in _lc(bpy.context.view_layer.layer_collection):
    if lc.name=="Scene Collection": continue
    lc.hide_viewport = lc.name!=AC
x=0
for k,o in parts.items(): o.location=(x,400,0); x+=110
from mathutils import Euler
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active; sp.clip_end=20000; sp.shading.type='SOLID'; r3=sp.region_3d
        r3.view_rotation=Euler((1.35,0,-0.45)).to_quaternion(); r3.view_location=Vector((0,-40,190)); r3.view_distance=900
result={"bad":{k:v for k,v in report.items() if v["nm"] or max(v["mm"])>100},"n_parts":len(parts),"dir":EXPORT_DIR,"files":len(os.listdir(EXPORT_DIR))}
