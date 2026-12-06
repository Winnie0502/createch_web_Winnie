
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
C=newcoll("Mutant Kit v3 (print parts)"); AS=newcoll("Mutant Kit v3 (assembled)")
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

# ---------- 10-petal head: sun Z20 m1.5, two layers of five planets ----------
M=1.5; ZS,ZP=20,10; GT=7.0; A=(ZS+ZP)*M/2+0.2; NP=10
R=29.5; WALL=3.0; ZPL=36.0; PLATE_T=4.0; BOSS=0.6; PEG_R=27.6
PIN=4.0; BORE=4.4; POSTS=7.0; ROOT_T=5.0; POST_H=ROOT_T+0.4; CAP_GAP=0.4; CR=4.3
GAP=0.6; SUN_T=2*GT+GAP
B_Z=BOSS+GT+GAP          # B planets sit on a spacer this high above the plate
A_COL=B_Z+GT+0.6+ROOT_T+1.0-(BOSS+GT)   # A collar reaches above the B petal layer
sun=extrude("Sun_Gear",[gear_outline(ZS),circle(2.1,24)],SUN_T)
boolean(sun,[box("x1",20.8,6.2,3.2,-0.2),cyl("x3",4.4,4.2,-0.2)],'DIFFERENCE'); parts["Sun_Gear"]=sun
def planet(name,collar):
    g=extrude(name,[gear_outline(ZP),circle(BORE/2,24)],GT)
    c=extrude(name+"c",[circle(CR,36),circle(BORE/2,24)],collar+0.3,GT-0.3)
    p=extrude(name+"p",[rect(POSTS,POSTS),circle(BORE/2,24)],POST_H+0.3,GT+collar-0.3)
    return boolean(g,[c,p],'UNION')
parts["Planet_A_x5"]=planet("Planet_A_x5",A_COL); parts["Planet_B_x5"]=planet("Planet_B_x5",0.6)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=12,radius=4.4,matrix=Matrix.Diagonal((1,1,0.85,1)))
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if not e.is_manifold])
cap=mesh_obj("Cap_x10",bm); boolean(cap,[cyl("ch",PIN/2-0.03,3.7,-0.1,seg=24)],'DIFFERENCE'); parts["Cap_x10"]=cap
PEGA=[math.radians(a) for a in (18,162,270)]
pl=extrude("Hub_Plate",[circle(R,96),[(-6.8,-6.8),(17.4,-6.8),(17.4,6.8),(-6.8,6.8)]]+[circle(1.6,20,PEG_R*math.cos(a),PEG_R*math.sin(a)) for a in PEGA],PLATE_T)
adds=[]
for i in range(NP):
    a=2*math.pi*i/NP; x,y=A*math.cos(a),A*math.sin(a)
    if i%2==0:
        top=BOSS+GT+A_COL+POST_H+3.9; adds.append(cyl("b%d"%i,CR,BOSS+0.3,PLATE_T-0.3,x,y,28))
    else:
        top=B_Z+GT+0.6+POST_H+3.9; adds.append(cyl("b%d"%i,CR,B_Z+0.3,PLATE_T-0.3,x,y,28))
    adds.append(cyl("p%d"%i,PIN/2,top+0.3,PLATE_T-0.3,x,y,24))
boolean(pl,adds,'UNION'); parts["Hub_Plate"]=pl
HC_H=ZPL-PLATE_T; SPIG=6.0
hc=extrude("Head_Cup",[circle(R,96),circle(R-WALL,96)],HC_H-3,3)
fl=extrude("hf",[circle(R,96),circle(SPIG+0.25,40),circle(3.5,20,0,-18)],3.3,0)
sl=extrude("hs",[circle(SPIG+3.0,40),circle(SPIG+0.25,40)],8.3,2.7)
po=[box("s1",4.5,14,TAB_Z-3+0.3,2.7,SBC-TABH/2,0),box("s2",4.5,14,TAB_Z-3+0.3,2.7,SBC+TABH/2,0)]
pg=[cyl("pg%d"%k,1.3,4.3,HC_H-0.3,PEG_R*math.cos(a),PEG_R*math.sin(a),20) for k,a in enumerate(PEGA)]
boolean(hc,[fl,sl]+po+pg,'UNION')
boolean(hc,[cyl("h1",0.9,9,TAB_Z-8,SBC-TABH/2,0,16),cyl("h2",0.9,9,TAB_Z-8,SBC+TABH/2,0,16)],'DIFFERENCE'); parts["Head_Cup"]=hc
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
# one wavy petal, printed 10 times, standing on its root block
BL_W,BL_H,HC=11.0,13.0,6.5
def wavy_petal(name,L=78,W=19,wave=3.6,twist=0.75):
    bm=bmesh.new(); N=96; S=16; T=2.4; rings=[]
    for i in range(N+1):
        u=i/N; z=11+L*u
        x=wave*math.sin(2*math.pi*1.25*u)*min(1,u*3)
        w=(4.6+(W/2-4.6)*math.sin(math.pi*min(u/0.5,1)*0.5))*(1-u**2.6)+0.5
        th=twist*math.sin(2*math.pi*1.25*u+0.6)*min(1,u*2.5)
        tt=T*0.5 if u<0.97 else 0.5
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
    tp=[hb.verts.new((x,ROOT_T,z)) for x,z in vs]; bt=[hb.verts.new((x,-ROOT_T,z)) for x,z in vs]
    hb.faces.new(tp); hb.faces.new(list(reversed(bt)))
    for j in range(4): hb.faces.new((bt[j],bt[(j+1)%4],tp[(j+1)%4],tp[j]))
    bmesh.ops.recalc_face_normals(hb,faces=hb.faces[:])
    boolean(ob,[mesh_obj(name+"h",hb)],'DIFFERENCE'); return ob
parts["Petal_x10"]=wavy_petal("Petal_x10")
# base cup with 10 leaf slots
bc=extrude("Base_Cup",[circle(49,128),circle(45,128)],27,3)
boolean(bc,[cyl("bf",49,3.3,0,seg=128),extrude("lip",[circle(49,128),circle(46.4,128)],3.0,30)],'UNION')
cutters=[box("usb",14,10,10,-1,0,47),box("wire",8,8,6,29,0,47)]
LEAF_A=[math.radians(18+36*k) for k in range(10)]
for k,a in enumerate(LEAF_A):
    c,s=math.cos(a),math.sin(a)
    pts=[(r*c-t*s,r*s+t*c) for r,t in ((40.5,-1.7),(50.5,-1.7),(50.5,1.7),(40.5,1.7))]
    cutters.append(extrude("ls%d"%k,[pts],24,10.2))
boolean(bc,cutters,'DIFFERENCE'); parts["Base_Cup"]=bc
LEAVES=[[[-7.5,29.5],[-3.1,29.5],[-2.7,29.7],[-2.6,30.0],[-2.6,33.0],[0.0,33.1],[1.7,35.5],[0.9,38.1],[1.3,42.9],[4.3,39.3],[4.6,39.1],[5.0,39.3],[7.6,42.2],[9.5,44.9],[11.2,48.4],[12.3,51.9],[14.9,47.4],[15.3,47.2],[18.4,48.8],[21.2,50.6],[24.0,53.2],[26.2,55.9],[27.5,51.3],[27.9,51.0],[32.4,51.4],[35.7,52.0],[39.4,53.3],[42.5,54.9],[41.9,49.9],[42.1,49.5],[46.5,47.9],[49.7,47.3],[51.5,47.2],[53.4,47.3],[56.7,48.0],[54.5,43.0],[54.6,42.5],[57.2,40.6],[59.8,39.3],[61.3,38.9],[62.9,38.7],[65.9,38.9],[63.5,34.6],[63.6,34.1],[66.5,31.2],[69.1,29.5],[70.5,28.9],[72.2,28.5],[75.2,28.3],[72.3,24.0],[72.2,23.6],[75.0,20.0],[77.4,18.0],[78.9,17.2],[80.5,16.6],[83.6,16.1],[80.1,11.7],[80.0,11.3],[82.5,7.2],[84.8,4.7],[84.2,3.0],[85.4,0.0],[82.5,0.0],[72.4,6.5],[64.8,11.2],[64.4,11.2],[63.1,10.8],[62.2,11.9],[60.6,13.2],[56.8,15.5],[56.3,15.5],[54.0,13.6],[53.1,15.6],[51.5,17.5],[49.5,19.0],[47.1,20.3],[46.6,20.2],[44.3,17.8],[43.5,19.7],[42.1,21.6],[40.4,23.0],[38.3,23.8],[37.9,23.6],[36.3,21.0],[35.9,22.5],[35.3,23.7],[34.2,24.5],[32.8,24.9],[32.5,24.8],[32.2,24.6],[31.8,21.9],[31.1,23.3],[30.1,24.4],[28.9,24.9],[27.6,24.9],[27.4,24.4],[27.8,21.5],[26.4,22.9],[24.6,23.9],[22.6,24.1],[20.2,23.8],[20.0,23.6],[19.9,23.3],[20.8,20.7],[19.3,21.4],[17.8,23.0],[17.5,23.2],[9.9,21.4],[5.0,20.6],[3.4,19.4],[1.4,22.1],[0.8,22.3],[0.5,21.8],[0.5,10.5],[-7.5,10.5]],[[-7.5,29.5],[-2.9,29.6],[-2.6,30.0],[-2.6,33.0],[0.4,33.0],[2.1,35.1],[2.2,35.4],[1.8,37.4],[2.5,40.3],[3.1,43.7],[5.7,39.5],[6.0,39.3],[6.4,39.3],[9.7,42.1],[11.8,44.3],[13.8,47.3],[15.9,51.2],[17.7,46.2],[18.1,45.9],[22.7,47.3],[25.6,48.6],[28.7,50.5],[32.1,53.4],[32.3,47.8],[32.7,47.4],[37.6,46.8],[40.8,46.8],[44.3,47.4],[48.3,48.9],[46.7,43.3],[46.9,42.9],[51.2,40.5],[53.9,39.7],[55.3,39.5],[56.9,39.5],[58.7,39.8],[60.7,40.2],[58.0,34.9],[58.1,34.4],[61.5,31.5],[64.0,30.2],[65.4,29.7],[67.0,29.5],[68.8,29.5],[70.8,29.7],[67.6,24.5],[67.6,24.0],[70.7,20.4],[73.0,18.6],[74.4,18.0],[75.9,17.5],[77.7,17.2],[79.7,17.1],[75.9,12.1],[75.8,11.7],[77.2,9.2],[78.6,7.4],[80.1,5.7],[81.3,4.7],[80.4,2.7],[81.5,0.0],[77.6,0.0],[68.1,5.0],[61.4,8.3],[61.0,8.2],[58.8,6.6],[57.8,8.3],[56.0,10.1],[54.0,11.5],[51.0,12.9],[50.5,12.8],[48.0,10.2],[46.9,12.5],[45.4,14.3],[43.6,15.5],[40.5,16.9],[40.0,16.7],[37.9,14.0],[37.0,16.1],[36.0,17.5],[34.7,18.4],[32.8,18.9],[32.3,18.6],[31.3,15.6],[30.8,17.1],[30.0,18.4],[28.7,19.3],[27.2,19.6],[26.9,19.5],[26.7,19.2],[26.6,16.2],[25.3,18.0],[23.9,19.1],[21.9,19.7],[19.9,19.7],[19.6,19.2],[20.1,16.5],[18.9,17.4],[17.2,18.4],[16.3,19.5],[16.0,19.6],[9.0,19.4],[4.5,19.7],[2.9,18.8],[1.4,21.5],[0.9,21.7],[0.5,21.2],[0.5,10.5],[-7.5,10.5]]]
for k,lp in enumerate(LEAVES): parts["Leaf_%s_x5"%"AB"[k]]=extrude("Leaf_%s_x5"%"AB"[k],[[tuple(p) for p in lp]],3.0)
def check(o):
    bm=bmesh.new(); bm.from_mesh(o.data); nm=sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    d=o.dimensions; return dict(nm=nm,mm=[round(d.x),round(d.y),round(d.z)])
report={k:check(o) for k,o in parts.items()}
def place(src,mat,name):
    o=D.objects.new(name,src.data); o.matrix_world=mat; AS.objects.link(o); return o
CUP_Z=-30
place(parts["Base_Cup"],Matrix.Translation((0,0,CUP_Z)),"v3_basecup")
Rx=Matrix.Rotation(math.pi/2,4,'X')
for k,a in enumerate(LEAF_A):     # leaf plane = radial vertical plane, x = outward from the cup wall
    place(parts["Leaf_%s_x5"%"AB"[k%2]],Matrix.Translation((49*math.cos(a),49*math.sin(a),CUP_Z))@Matrix.Rotation(a,4,'Z')@Rx@Matrix.Translation((0,0,-1.5)),"v3_leaf%d"%k)
for n in ("Plant_1_Base","Plant_2_Middle","Plant_3_Top","Frond_L","Frond_R"): place(parts[n],Matrix(),"v3_"+n)
zx=Vector((1,0,0)); zz=HN.normalized(); zy=zz.cross(zx).normalized()
Hm=Matrix.Translation(NECK_END*K)@Matrix(((zx.x,zy.x,zz.x,0),(zx.y,zy.y,zz.y,0),(zx.z,zy.z,zz.z,0),(0,0,0,1)))
place(parts["Head_Cup"],Hm,"v3_cup"); place(parts["Hub_Plate"],Hm@Matrix.Translation((0,0,ZPL-PLATE_T)),"v3_plate")
place(parts["Sun_Gear"],Hm@Matrix.Translation((0,0,ZPL+BOSS)),"v3_sun")
place(parts["Floret_Disk"],Hm@Matrix.Translation((0,0,ZPL+BOSS+SUN_T+0.2)),"v3_disk")
PETALS=[]
for i in range(NP):
    a=2*math.pi*i/NP; c,s=math.cos(a),math.sin(a)
    if i%2==0: gz=ZPL+BOSS; rz=gz+GT+A_COL
    else: gz=ZPL+B_Z; rz=gz+GT+0.6
    place(parts["Planet_A_x5" if i%2==0 else "Planet_B_x5"],Hm@Matrix.Translation((A*c,A*s,gz))@Matrix.Rotation(a,4,'Z'),"v3_planet%d"%i)
    Rm=Matrix(((-s,0,c,0),(c,0,s,0),(0,1,0,0),(0,0,0,1)))
    Mp=Matrix.Translation((A*c,A*s,rz+ROOT_T/2))@Rm@Matrix.Translation((0,0,-HC))
    PETALS.append((place(parts["Petal_x10"],Hm@Mp,"v3_petal%d"%i),Hm,Mp,Vector((A*c,A*s,0)),i%2))
    place(parts["Cap_x10"],Hm@Matrix.Translation((A*c,A*s,rz+POST_H+CAP_GAP)),"v3_cap%d"%i)
