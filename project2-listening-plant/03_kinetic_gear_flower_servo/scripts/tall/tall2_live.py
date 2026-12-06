import bpy, os
EXPORT_DIR="/Users/wn./coding作业/project2/tall_gear_flower_v2_stl"
us=bpy.context.scene.unit_settings; us.system='METRIC'; us.scale_length=0.001; us.length_unit='MILLIMETERS'

import bpy, bmesh, math, os
from mathutils import Vector, Matrix
D=bpy.data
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
TUBE_R,TUBE_IN=9.0,6.6
# ================= HEAD (gears / cup / plate / caps) =================
sun=extrude("Sun_Gear",[gear_outline(ZS),circle(3.1,32)],GT)
boolean(sun,[box("x1",36,7.6,3.2,-0.2),box("x2",7.6,36,3.2,-0.2),cyl("x3",4.6,4.2,-0.2)],'DIFFERENCE'); parts["Sun_Gear"]=sun
def planet(name,collar):
    g=extrude(name,[gear_outline(ZP),circle(BORE/2,32)],GT)
    c=extrude(name+"c",[circle(7.5,48),circle(BORE/2,32)],collar+0.3,GT-0.3)
    p=extrude(name+"p",[[(math.cos(math.pi/4+k*math.pi/2)*POSTS/math.sqrt(2),math.sin(math.pi/4+k*math.pi/2)*POSTS/math.sqrt(2)) for k in range(4)],circle(BORE/2,32)],POST_H+0.3,GT+collar-0.3)
    return boolean(g,[c,p],'UNION')
parts["Planet_A_x4"]=planet("Planet_A_x4",COL_A); parts["Planet_B_x4"]=planet("Planet_B_x4",COL_B)
# caps: little warty pods instead of plain caps
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=32,v_segments=16,radius=6.2,matrix=Matrix.Diagonal((1,1,0.8,1)))
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if not e.is_manifold])
for v in bm.verts:
    if v.co.z>0.3:
        a=math.atan2(v.co.y,v.co.x); v.co.z+=0.6*max(0,math.sin(a*5))*(v.co.z/5)
cap=mesh_obj("Cap_x8",bm)
boolean(cap,[cyl("ch",PIN/2-0.05,3.7,-0.1,seg=32)],'DIFFERENCE'); parts["Cap_x8"]=cap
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
fl=extrude("hf",[circle(R,128),circle(TUBE_IN,32)],3.3,0)
sl=extrude("hs",[circle(TUBE_R+0.8,40),circle(TUBE_IN,32)],8.3,2.7)
po=[box("s1",4.5,14,TAB_Z-3+0.3,2.7,SBC-TABH/2,0),box("s2",4.5,14,TAB_Z-3+0.3,2.7,SBC+TABH/2,0)]
pg=[cyl("pg%d"%k,1.3,4.3,HC_H-0.3,PEG_R*math.cos(a),PEG_R*math.sin(a),20) for k,a in enumerate(PEGA)]
boolean(hc,[fl,sl]+po+pg,'UNION')
boolean(hc,[cyl("h1",0.9,9,TAB_Z-8,SBC-TABH/2,0,16),cyl("h2",0.9,9,TAB_Z-8,SBC+TABH/2,0,16)],'DIFFERENCE'); parts["Head_Cup"]=hc
# ---------- centre: post + stamen crown + eye (all turn with the sun gear) ----------
CROWN_Z=24.0     # crown sits this far in front of the sun gear face (clears petal roots)
post=cyl("Crown_Post",5.0,CROWN_Z,0,seg=40)
boolean(post,[cyl("pp",2.95,4.3,-4.0,seg=24)],'UNION'); parts["Crown_Post"]=post
loops=[circle(12,64)]
crown=extrude("Stamen_Crown",loops,2.6)
fil=[]
for k in range(14):
    a0=2*math.pi*k/14; L=17+ (k%3)*3; pts=[]; n=24
    for j in range(n+1):
        u=j/n; r=10+u*L; a=a0+0.55*u*u*(1 if k%2 else 0.7)
        pts.append(Vector((r*math.cos(a),r*math.sin(a),0)))
    left=[];right=[]
    for j,p in enumerate(pts):
        t=(pts[min(j+1,n)]-pts[max(j-1,0)]).normalized(); nn=Vector((-t.y,t.x,0)); w=1.25-0.15*j/n
        left.append(p+nn*w); right.append(p-nn*w)
    tip=pts[-1]; knob=[(tip.x+2.3*math.cos(2*math.pi*q/20),tip.y+2.3*math.sin(2*math.pi*q/20)) for q in range(20)]
    fil.append(extrude("f%d"%k,[[(v.x,v.y) for v in right]+[(v.x,v.y) for v in reversed(left)]],2.6))
    fil.append(extrude("k%d"%k,[knob],2.6))
boolean(crown,fil,'UNION'); parts["Stamen_Crown"]=crown
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=32,radius=11,matrix=Matrix.Diagonal((1,1,0.6,1)))
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if not e.is_manifold])
for v in bm.verts:
    r=math.hypot(v.co.x,v.co.y)
    if v.co.z>0.4 and r<4.5: v.co.z-=(4.5-r)*0.7
parts["Centre_Eye"]=mesh_obj("Centre_Eye",bm)
# ---------- forked twisted ribbon petals (print standing on the root block) ----------
PET=[(70,10,2.8,-2.6,0.20,0.26),(76,9,-3.2,2.4,0.24,0.18),(66,11,3.4,-2.0,0.18,0.28),(74,9.5,-2.6,3.0,0.26,0.20),
     (68,10.5,2.4,-3.4,0.22,0.24),(78,9,-3.0,2.2,0.18,0.25),(64,11,3.6,-2.6,0.25,0.22),(72,10,-2.2,3.2,0.20,0.20)]
def blade(bm,L,w0,tw,lean,side):
    N=64; S=14; T=2.3; rings=[]
    for i in range(N+1):
        u=i/N; z=17+L*u
        x=side*L*(lean*u**1.3)+side*1.5*math.sin(math.pi*u)
        w=(w0*math.sin(math.pi*min(u/0.4,1)*0.5)*(1-u**1.8)+ (1-u)*4.5)*0.5+0.35
        th=tw*u**1.3; tt=T*0.5 if u<0.97 else 0.45
        ring=[]
        for j in range(S):
            a=2*math.pi*j/S; cx=math.copysign(abs(math.cos(a))**0.4,math.cos(a))*w; cy=math.copysign(abs(math.sin(a))**0.4,math.sin(a))*tt
            ring.append(bm.verts.new((x+cx*math.cos(th)-cy*math.sin(th),cx*math.sin(th)+cy*math.cos(th),z)))
        rings.append(ring)
    for i in range(N):
        for j in range(S): bm.faces.new((rings[i][j],rings[i][(j+1)%S],rings[i+1][(j+1)%S],rings[i+1][j]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
def petal(k,p):
    L,w,tw1,tw2,l1,l2=p; name="Petal_%d"%(k+1)
    b1=bmesh.new(); blade(b1,L,w,tw1,l1,1); bmesh.ops.recalc_face_normals(b1,faces=b1.faces[:]); o1=mesh_obj(name,b1)
    b2=bmesh.new(); blade(b2,L*0.82,w*0.85,tw2,l2,-1); bmesh.ops.recalc_face_normals(b2,faces=b2.faces[:]); o2=mesh_obj(name+"b2",b2)
    blk=box(name+"b",BL_W,ROOT_T,BL_H)
    boolean(o1,[o2,blk],'UNION')
    hs=POSTS+0.4; d=hs/math.sqrt(2); hb=bmesh.new(); vs=[(0,11-d),(d,11),(0,11+d),(-d,11)]
    top=[hb.verts.new((x,ROOT_T,z)) for x,z in vs]; bot=[hb.verts.new((x,-ROOT_T,z)) for x,z in vs]
    hb.faces.new(top); hb.faces.new(list(reversed(bot)))
    for j in range(4): hb.faces.new((bot[j],bot[(j+1)%4],top[(j+1)%4],top[j]))
    bmesh.ops.recalc_face_normals(hb,faces=hb.faces[:])
    boolean(o1,[mesh_obj(name+"h",hb)],'DIFFERENCE'); return o1
BL_W,BL_H=22.0,22.0
for k,p in enumerate(PET): parts["Petal_%d"%(k+1)]=petal(k,p)
# ================= STEM: knobbly S-curve, printed standing =================
def knob_tube(name,L,dth,foot=0.0,nodes=7,amp=1.8):
    bm=bmesh.new(); N=96; S=28; O=[];I=[]; p=Vector((0,0,0)); phi=0.0
    for i in range(N+1):
        s=L*i/N
        if i>0:
            phi_mid=dth*(s-L/N/2)/L; p=p+Vector((math.sin(phi_mid),0,math.cos(phi_mid)))*(L/N)
        phi=dth*s/L
        t=Vector((math.sin(phi),0,math.cos(phi))); n_=Vector((math.cos(phi),0,-math.sin(phi))); b=Vector((0,1,0))
        bump=0.0 if s<foot else amp*math.sin(math.pi*nodes*(s-foot)/(L-foot))**2
        r=TUBE_R+bump
        O.append([bm.verts.new(p+n_*r*math.cos(2*math.pi*j/S)+b*r*math.sin(2*math.pi*j/S)) for j in range(S)])
        I.append([bm.verts.new(p+n_*TUBE_IN*math.cos(2*math.pi*j/S)+b*TUBE_IN*math.sin(2*math.pi*j/S)) for j in range(S)])
    for i in range(N):
        for j in range(S):
            j2=(j+1)%S
            bm.faces.new((O[i][j],O[i][j2],O[i+1][j2],O[i+1][j])); bm.faces.new((I[i][j],I[i+1][j],I[i+1][j2],I[i][j2]))
    for j in range(S):
        j2=(j+1)%S
        bm.faces.new((O[0][j2],O[0][j],I[0][j],I[0][j2])); bm.faces.new((O[-1][j],O[-1][j2],I[-1][j2],I[-1][j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    return mesh_obj(name,bm), p.copy(), dth
SEGS=[("Stem_1",94.0,math.radians(18),34.0),("Stem_2",94.0,math.radians(-25),0.0),("Stem_3",94.0,math.radians(-23),0.0)]
for nm_,L,dth,foot in SEGS:
    o,_,_=knob_tube(nm_,L,dth,foot); parts[nm_]=o
# neck: hex outside (prints lying flat), round hole inside
def neck_pipe(name,path,af_o,ri):
    bm=bmesh.new(); n=len(path); B=Vector((0,0,1)); O=[];I=[]; S=12
    ro=af_o/math.sqrt(3)
    for i,p in enumerate(path):
        T=(path[min(i+1,n-1)]-path[max(i-1,0)]).normalized(); N=B.cross(T).normalized()
        hexv=[N*ro*math.cos(k*math.pi/3)+B*ro*math.sin(k*math.pi/3) for k in range(6)]
        ring=[]
        for j in range(S):      # 12 points on the hexagon so inner/outer match
            k=j//2; f=(j%2)*0.5; ring.append(bm.verts.new(p+hexv[k].lerp(hexv[(k+1)%6],f)))
        O.append(ring)
        I.append([bm.verts.new(p+N*ri*math.cos(2*math.pi*j/S)+B*ri*math.sin(2*math.pi*j/S)) for j in range(S)])
    for i in range(n-1):
        for j in range(S):
            j2=(j+1)%S
            bm.faces.new((O[i][j],O[i][j2],O[i+1][j2],O[i+1][j])); bm.faces.new((I[i][j],I[i+1][j],I[i+1][j2],I[i][j2]))
    for j in range(S):
        j2=(j+1)%S
        bm.faces.new((O[0][j2],O[0][j],I[0][j],I[0][j2])); bm.faces.new((O[-1][j],O[-1][j2],I[-1][j2],I[-1][j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    zmin=min(v.co.z for v in bm.verts); bmesh.ops.translate(bm,verts=bm.verts[:],vec=(0,0,-zmin))
    return mesh_obj(name,bm), -zmin
NECK_ARC=math.radians(90-23+2)   # from stem end angle to horizontal
NR=30.0
npath=[Vector((0,0,0)),Vector((10,0,0))]
for k in range(1,29):
    a=NECK_ARC*k/28; npath.append(Vector((10+NR*math.sin(a),NR-NR*math.cos(a),0)))
tend=Vector((math.cos(NECK_ARC),math.sin(NECK_ARC),0)); npath.append(npath[-1]+tend*14)
neck,NECK_OFF=neck_pipe("Neck",npath,21.0,TUBE_IN); parts["Neck"]=neck
con=extrude("Connector_x4",[circle(6.3,40),circle(4.3,32)],CON_L); parts["Connector_x4"]=con
# ================= BASE =================
bc=extrude("Base_Cup",[circle(R,128),circle(R-WALL,128)],BASE_H-3,3)
bf=cyl("bf",R,3.3,0,seg=128)
bs=extrude("bs",[circle(13,64),circle(TUBE_R+0.3,48)],BASE_H-2.7,2.7)
BPEG=[math.radians(a) for a in (0,120,240)]
bp=[cyl("bp%d"%k,1.3,4.3,BASE_H-0.3,PEG_R*math.cos(a),PEG_R*math.sin(a),20) for k,a in enumerate(BPEG)]
boolean(bc,[bf,bs]+bp,'UNION')
boolean(bc,[box("slot",10,8,9,3,11.5,0),box("usb",14,10,10,-1,0,R-1.5)],'DIFFERENCE'); parts["Base_Cup"]=bc
NL=12; SLOT_R=30.0
slots=[]
for k in range(NL):
    a=2*math.pi*k/NL; c,s=math.cos(a),math.sin(a)
    slots.append([(SLOT_R*c+dx*c-dy*s, SLOT_R*s+dx*s+dy*c) for dx,dy in ((-6.7,-1.45),(6.7,-1.45),(6.7,1.45),(-6.7,1.45))])
lid=extrude("Leaf_Ring_Lid",[circle(R,128),circle(13.4,64)]+[circle(1.6,20,PEG_R*math.cos(a),PEG_R*math.sin(a)) for a in BPEG],3.0)
boolean(lid,[extrude("sl%d"%k,[sp],4.0,-0.5) for k,sp in enumerate(slots)],'DIFFERENCE'); parts["Leaf_Ring_Lid"]=lid
LEAVES=[[[-10.2,15.8],[-6.8,15.4],[-6.5,15.5],[-6.3,15.7],[-5.7,22.6],[-5.6,24.8],[-5.7,26.3],[-6.0,28.0],[-7.0,30.8],[-3.3,29.5],[-3.0,29.6],[-2.8,29.8],[-0.5,35.0],[0.4,37.7],[0.6,39.2],[0.7,40.9],[0.7,42.8],[0.3,45.0],[3.7,42.9],[4.2,42.9],[8.1,48.5],[9.6,51.1],[10.2,52.6],[10.7,54.3],[11.2,57.4],[14.3,54.3],[14.8,54.2],[21.3,58.1],[23.0,59.3],[24.1,60.3],[25.1,61.6],[26.5,64.0],[28.9,60.0],[29.2,59.8],[36.0,60.5],[38.6,61.3],[39.9,61.9],[41.1,62.8],[42.9,65.0],[44.2,60.3],[44.6,60.0],[50.2,59.5],[52.8,59.7],[54.1,60.1],[55.5,60.7],[56.8,61.6],[58.3,63.0],[58.4,58.0],[58.7,57.6],[64.4,55.9],[66.9,55.6],[68.3,55.7],[69.7,56.1],[72.2,57.4],[71.0,52.4],[71.1,52.0],[74.8,49.3],[76.3,48.3],[77.9,47.7],[79.2,47.5],[78.7,45.7],[78.8,45.3],[80.3,43.8],[87.0,38.5],[79.6,42.9],[77.5,43.6],[74.6,44.4],[74.1,44.2],[71.4,39.9],[71.3,40.9],[71.0,42.4],[70.7,43.0],[70.1,44.0],[69.3,44.7],[68.4,45.2],[66.4,45.7],[63.8,45.8],[63.0,45.7],[62.8,45.6],[61.1,40.6],[60.5,42.1],[59.8,43.2],[58.9,43.9],[58.1,44.3],[57.1,44.4],[55.6,44.3],[54.2,43.9],[52.1,43.0],[51.9,42.6],[51.6,37.7],[50.8,38.9],[49.9,39.6],[49.0,40.0],[48.2,40.1],[47.3,40.0],[46.1,39.6],[43.2,37.9],[43.0,37.5],[43.9,32.9],[42.8,34.0],[41.3,34.9],[39.9,35.2],[38.3,34.9],[36.0,34.0],[35.3,33.6],[35.1,33.3],[35.1,33.0],[36.9,29.1],[35.5,30.0],[34.3,30.6],[33.2,30.9],[32.2,30.9],[31.3,30.7],[30.1,30.2],[29.1,29.5],[27.9,28.4],[27.7,28.1],[27.8,27.7],[30.4,24.4],[28.9,24.9],[27.6,25.0],[26.6,25.0],[25.7,24.7],[25.0,24.2],[24.1,23.3],[22.4,20.8],[22.5,20.3],[25.6,17.7],[24.0,17.9],[22.7,17.8],[21.1,17.4],[19.9,16.7],[18.8,15.8],[16.6,13.7],[16.4,13.4],[16.6,12.9],[19.6,11.3],[17.7,11.2],[15.9,10.9],[14.5,10.5],[12.7,9.7],[10.6,8.4],[9.8,8.0],[6.3,4.5],[6.2,4.2],[6.3,3.8],[6.0,2.1],[6.0,-6.0],[-6.0,-6.0],[-6.0,2.0],[-5.6,2.0],[-5.3,2.3],[-4.7,6.0],[-4.4,6.4],[-4.3,6.7],[-5.0,9.2],[-5.7,12.4],[-8.9,14.1]],[[-7.6,17.0],[-4.9,16.5],[-4.6,16.6],[-4.4,16.8],[-3.8,19.5],[-2.4,25.1],[-2.0,27.1],[-2.0,30.0],[-2.3,32.5],[0.8,31.3],[1.1,31.3],[1.3,31.5],[4.3,36.7],[5.7,39.7],[6.3,41.8],[6.5,43.3],[6.6,45.0],[6.6,46.9],[9.6,44.9],[9.9,44.9],[10.2,45.0],[14.8,51.0],[16.4,53.3],[17.8,56.0],[18.3,57.6],[18.7,59.5],[21.5,56.4],[22.0,56.3],[24.7,57.8],[29.5,60.1],[31.2,61.1],[32.3,61.9],[33.4,62.9],[34.3,64.1],[35.2,65.6],[37.5,61.5],[37.9,61.2],[44.8,61.7],[46.6,62.0],[47.8,62.4],[49.1,62.9],[50.2,63.7],[51.3,64.8],[52.4,66.1],[53.7,61.2],[54.1,60.9],[59.8,60.4],[61.6,60.5],[62.9,60.6],[64.7,61.2],[65.9,61.9],[67.3,62.8],[68.6,64.1],[68.6,58.8],[68.9,58.4],[73.1,57.0],[75.3,56.5],[77.1,56.3],[78.9,56.4],[78.9,54.4],[79.1,54.1],[80.8,53.1],[88.7,49.6],[80.4,52.0],[77.2,52.5],[74.7,52.7],[74.3,52.3],[72.7,47.5],[72.1,49.0],[71.3,50.1],[70.4,50.9],[69.4,51.4],[68.4,51.7],[66.8,51.9],[65.3,51.7],[63.7,51.4],[61.5,50.7],[61.2,50.4],[60.8,45.4],[59.3,46.9],[57.9,47.6],[56.4,47.8],[54.5,47.4],[52.3,46.4],[49.8,45.0],[49.7,44.6],[50.4,40.3],[49.3,41.2],[47.7,41.9],[46.2,42.1],[44.4,41.8],[42.2,41.0],[39.8,39.8],[39.6,39.6],[39.5,39.2],[40.9,35.6],[38.9,36.6],[37.8,36.8],[36.7,36.9],[34.8,36.5],[33.2,35.6],[31.4,34.2],[30.7,33.5],[30.6,33.2],[33.1,29.4],[31.6,29.7],[30.4,29.8],[29.3,29.7],[28.0,29.1],[26.9,28.3],[26.1,27.3],[24.1,24.1],[24.1,23.6],[27.0,20.8],[25.6,20.8],[24.4,20.7],[23.4,20.3],[22.5,19.9],[20.6,18.4],[17.4,15.0],[17.3,14.6],[17.5,14.4],[20.1,12.6],[18.4,12.5],[16.2,12.0],[15.0,11.5],[13.3,10.7],[11.8,9.7],[9.9,8.2],[9.3,7.9],[6.0,4.5],[6.0,4.0],[6.5,3.4],[6.0,1.2],[6.0,-6.0],[-6.0,-6.0],[-6.0,2.0],[-5.5,2.0],[-5.2,2.3],[-4.3,6.3],[-3.5,6.5],[-3.3,7.0],[-3.6,9.2],[-3.9,12.3],[-6.1,13.8]],[[-9.8,16.4],[-7.0,16.3],[-6.7,16.4],[-6.5,16.7],[-6.4,19.7],[-5.9,24.8],[-5.8,27.1],[-6.1,29.7],[-6.9,32.5],[-3.8,31.8],[-3.5,31.9],[-3.3,32.1],[-1.0,38.1],[0.0,41.5],[0.3,43.3],[0.4,44.6],[0.2,46.8],[-0.1,48.4],[3.3,46.8],[3.6,46.8],[3.9,47.0],[7.7,53.0],[9.1,55.6],[9.8,57.3],[10.1,58.6],[10.5,61.6],[13.6,59.3],[14.1,59.3],[20.4,63.9],[22.6,65.8],[23.7,67.1],[24.3,68.2],[24.9,69.5],[25.3,70.9],[28.3,67.4],[28.8,67.2],[34.9,69.3],[37.4,70.5],[38.7,71.4],[39.6,72.3],[40.6,73.9],[41.3,75.2],[43.5,71.2],[43.9,71.0],[48.4,71.7],[50.9,72.3],[52.9,73.0],[54.7,74.3],[55.6,72.5],[56.0,72.3],[57.7,72.3],[66.2,73.2],[57.5,71.0],[54.7,69.8],[52.3,68.5],[52.1,68.0],[53.0,63.5],[51.8,64.2],[50.7,64.6],[49.7,64.8],[48.7,64.7],[46.9,64.2],[45.6,63.6],[44.5,62.7],[42.2,60.9],[41.3,59.9],[41.3,59.6],[43.1,55.4],[41.4,55.9],[39.7,56.0],[38.0,55.6],[36.4,54.7],[34.3,53.0],[32.0,50.4],[32.1,50.0],[34.2,46.9],[33.0,47.1],[31.9,47.1],[30.9,46.9],[29.9,46.6],[29.1,46.2],[28.1,45.4],[26.3,43.4],[24.9,41.2],[24.5,40.5],[24.7,40.2],[27.4,37.6],[26.2,37.5],[24.7,37.1],[23.8,36.6],[22.8,35.8],[22.0,34.8],[21.3,33.7],[19.6,29.6],[19.8,29.1],[23.0,27.1],[21.8,26.8],[20.7,26.4],[19.8,25.9],[18.7,25.0],[17.1,22.9],[14.4,18.4],[14.4,18.1],[14.7,17.8],[17.2,16.7],[15.9,16.2],[14.1,15.3],[12.7,14.4],[11.4,13.3],[9.7,11.4],[7.4,8.5],[5.0,4.9],[4.9,4.6],[5.1,4.4],[6.0,3.9],[5.8,2.4],[6.0,2.0],[6.0,-6.0],[-6.0,-6.0],[-6.0,2.0],[-5.6,2.1],[-5.4,2.4],[-5.2,5.1],[-4.2,5.4],[-4.0,5.6],[-4.0,5.9],[-5.3,10.4],[-6.8,11.3],[-8.1,13.8]],[[-10.3,16.8],[-7.6,16.9],[-7.3,17.0],[-7.2,17.3],[-7.2,20.4],[-7.0,26.0],[-7.0,28.0],[-7.4,30.8],[-8.4,33.7],[-5.3,33.3],[-4.8,33.5],[-2.8,39.9],[-2.1,43.4],[-2.0,45.0],[-2.0,46.7],[-2.3,48.5],[-2.7,49.8],[0.6,48.8],[0.9,48.8],[1.2,49.0],[4.5,55.4],[5.7,58.2],[6.2,59.7],[6.4,61.2],[6.5,63.0],[6.4,64.3],[9.8,62.7],[10.3,62.7],[15.4,67.9],[17.3,70.2],[18.1,71.5],[18.6,72.9],[19.0,74.5],[19.1,75.7],[22.5,73.5],[22.9,73.4],[27.2,76.3],[29.5,78.1],[31.1,79.8],[31.9,81.0],[32.4,82.0],[34.0,80.7],[34.4,80.7],[35.8,81.5],[42.7,86.5],[36.3,80.3],[35.4,79.2],[35.2,78.7],[32.8,75.1],[32.8,74.6],[35.6,71.2],[34.4,71.2],[32.8,70.9],[31.6,70.3],[30.4,69.5],[29.5,68.6],[28.4,67.2],[26.3,63.3],[25.6,62.0],[25.6,61.5],[28.8,58.7],[27.6,58.5],[26.2,58.0],[25.3,57.5],[24.2,56.7],[23.4,55.7],[22.6,54.7],[21.1,51.6],[20.1,48.6],[20.1,48.3],[20.3,48.1],[23.5,45.9],[21.5,45.1],[20.8,44.5],[19.8,43.6],[18.7,41.8],[17.8,39.5],[16.7,34.2],[17.0,33.9],[19.8,32.5],[18.9,32.0],[17.8,31.1],[16.9,30.1],[16.2,29.0],[15.1,26.7],[13.0,21.1],[13.1,20.8],[13.3,20.6],[15.8,19.8],[14.3,18.8],[13.0,17.8],[11.9,16.7],[10.7,15.2],[8.5,12.0],[4.4,4.8],[4.4,4.5],[4.6,4.2],[5.8,3.8],[5.7,2.4],[6.0,2.0],[6.0,-6.0],[-6.0,-6.0],[-6.0,2.0],[-5.7,2.1],[-5.5,2.4],[-5.4,4.5],[-4.2,4.8],[-4.0,5.0],[-3.9,5.3],[-5.3,9.2],[-6.4,9.9],[-8.2,13.5]],[[-6.0,-6.0],[-6.0,2.0],[-5.5,2.0],[-5.2,2.3],[-3.9,6.6],[-3.3,6.9],[-3.1,7.2],[-3.5,10.4],[-3.5,13.0],[-3.9,13.9],[-3.6,15.9],[-2.6,20.5],[-2.3,22.5],[-2.3,24.9],[-2.8,27.6],[-0.0,26.5],[0.3,26.5],[0.6,26.7],[2.9,31.1],[3.9,33.8],[4.3,35.3],[4.4,37.0],[4.3,40.1],[6.9,38.3],[7.3,38.3],[7.6,38.4],[11.0,43.4],[12.5,46.1],[13.4,48.5],[14.0,51.6],[16.5,48.9],[17.1,48.9],[19.2,50.2],[23.0,52.4],[24.8,53.7],[26.4,55.4],[27.8,57.8],[30.0,54.1],[30.4,53.9],[35.9,54.4],[38.6,55.0],[39.9,55.6],[41.1,56.4],[42.3,57.7],[42.9,58.6],[44.2,54.2],[44.6,53.9],[49.7,53.7],[51.0,53.8],[52.3,54.1],[53.7,54.6],[55.1,55.5],[57.3,57.6],[57.6,52.9],[57.9,52.5],[62.7,51.5],[65.4,51.4],[66.8,51.6],[68.3,52.1],[70.9,53.6],[69.9,48.6],[70.1,48.1],[74.2,45.6],[75.3,45.0],[76.5,44.6],[77.9,44.5],[79.3,44.6],[81.1,45.1],[82.2,45.5],[79.8,40.6],[79.8,40.1],[83.0,36.8],[84.5,35.8],[85.6,35.3],[85.2,34.0],[85.2,33.7],[86.5,32.0],[92.1,25.5],[85.7,31.1],[83.8,32.2],[81.9,33.0],[81.4,32.9],[77.5,28.8],[77.7,29.9],[77.8,31.6],[77.7,32.3],[77.2,33.5],[76.6,34.3],[75.8,35.0],[74.4,35.7],[72.9,36.2],[71.6,36.5],[71.2,36.3],[68.6,31.7],[68.4,33.7],[68.2,34.5],[67.7,35.6],[67.3,36.2],[66.6,36.8],[65.2,37.4],[63.2,37.7],[61.5,37.7],[61.2,37.6],[59.7,32.6],[59.4,33.6],[58.8,34.9],[58.3,35.4],[57.5,36.0],[56.6,36.3],[55.7,36.4],[53.8,36.0],[51.8,35.1],[51.5,34.9],[51.2,30.0],[50.8,30.7],[49.9,31.7],[49.0,32.2],[48.2,32.4],[47.3,32.3],[46.5,32.1],[43.6,30.7],[43.4,30.2],[44.1,26.1],[43.0,27.3],[41.5,28.3],[40.1,28.6],[38.8,28.6],[36.0,27.9],[35.6,27.6],[35.6,27.2],[37.0,23.8],[34.8,25.3],[33.7,25.7],[32.6,25.9],[31.6,25.8],[30.4,25.4],[29.2,24.7],[28.1,23.9],[28.0,23.6],[28.0,23.3],[30.0,20.4],[29.2,20.7],[27.8,21.0],[26.7,20.9],[25.8,20.7],[25.0,20.2],[24.3,19.7],[22.3,17.1],[22.4,16.7],[24.7,14.3],[23.2,14.5],[21.9,14.4],[20.9,14.1],[19.9,13.7],[18.3,12.6],[16.0,10.7],[16.0,10.4],[16.1,10.1],[18.1,8.6],[16.3,8.6],[14.6,8.4],[13.2,8.0],[11.4,7.3],[10.3,7.2],[6.5,4.0],[6.5,3.6],[6.7,3.1],[6.0,0.7],[6.0,-6.0]],[[-12.8,18.6],[-9.1,18.1],[-8.8,18.2],[-8.6,18.4],[-8.3,21.8],[-7.5,27.4],[-7.2,30.0],[-7.4,32.8],[-8.2,36.1],[-4.3,34.8],[-4.0,34.8],[-3.8,35.0],[-0.6,41.3],[0.2,43.1],[0.8,45.0],[1.2,47.1],[1.3,48.6],[1.2,51.2],[0.9,53.1],[4.9,50.6],[5.2,50.5],[5.5,50.7],[10.4,57.0],[12.2,59.8],[13.1,61.7],[13.7,63.1],[14.1,64.7],[14.4,66.6],[17.9,63.0],[18.3,62.9],[21.0,64.2],[26.8,66.9],[29.0,68.1],[30.5,69.4],[31.4,70.5],[32.3,71.8],[33.0,73.3],[35.9,68.1],[36.3,67.8],[43.5,68.2],[45.3,68.4],[46.4,68.8],[48.0,69.5],[49.1,70.2],[50.6,71.8],[51.6,73.3],[53.1,67.5],[53.4,67.2],[58.3,66.6],[61.0,66.4],[63.2,66.7],[64.3,67.1],[65.4,67.7],[65.8,65.2],[66.1,64.9],[67.9,64.3],[76.4,63.0],[67.8,63.1],[64.2,62.3],[61.5,61.4],[61.2,61.0],[61.0,55.1],[59.5,56.7],[58.6,57.3],[57.6,57.7],[56.6,57.9],[55.6,57.8],[54.7,57.6],[53.4,57.0],[51.3,55.7],[49.0,54.0],[50.2,47.9],[48.6,49.2],[47.0,49.8],[46.1,49.9],[45.2,49.9],[43.5,49.4],[41.2,48.0],[38.8,46.1],[38.6,45.9],[38.6,45.5],[40.8,41.1],[39.5,41.8],[38.3,42.2],[37.2,42.4],[36.2,42.3],[35.3,42.1],[34.1,41.6],[32.4,40.3],[30.8,38.4],[30.2,37.6],[30.1,37.3],[30.3,37.1],[33.4,33.2],[32.0,33.5],[30.4,33.5],[29.4,33.3],[28.4,32.7],[27.5,31.8],[26.8,30.8],[26.1,29.3],[25.2,26.8],[25.3,26.3],[29.2,23.3],[27.9,23.3],[26.7,23.2],[25.7,22.9],[24.5,22.2],[22.9,20.9],[19.5,16.8],[19.4,16.4],[19.7,16.1],[22.9,14.5],[21.2,14.3],[19.0,13.8],[17.1,13.1],[14.9,11.9],[13.0,10.6],[9.9,8.0],[6.3,4.4],[5.9,2.3],[6.0,2.0],[6.0,-6.0],[-6.0,-6.0],[-6.0,2.0],[-5.6,2.1],[-5.4,2.4],[-4.9,6.1],[-5.9,8.5],[-6.9,11.5],[-9.0,12.7],[-10.7,15.5]]]
for k,lp in enumerate(LEAVES): parts["Leaf_%d_x2"%(k+1)]=extrude("Leaf_%d_x2"%(k+1),[[tuple(p) for p in lp]],2.4)
# ================= checks / export =================
def check(o):
    bm=bmesh.new(); bm.from_mesh(o.data); nm=sum(1 for e in bm.edges if not e.is_manifold); v=bm.calc_volume(); bm.free()
    d=o.dimensions; return dict(nm=nm,cm3=round(abs(v)/1000,1),mm=[round(d.x),round(d.y),round(d.z)])
report={k:check(o) for k,o in parts.items()}
if EXPORT_DIR:
    os.makedirs(EXPORT_DIR,exist_ok=True)
    for k,o in parts.items():
        for x in bpy.context.view_layer.objects: x.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active=o
        bpy.ops.wm.stl_export(filepath=os.path.join(EXPORT_DIR,k+".stl"),export_selected_objects=True,global_scale=1.0,use_scene_unit=False)
# ================= assembly =================
def place(src,mat,name):
    o=D.objects.new(name,src.data); o.matrix_world=mat; AS.objects.link(o); return o
Rx=Matrix.Rotation(math.pi/2,4,'X')
place(parts["Base_Cup"],Matrix(),"a_base"); place(parts["Leaf_Ring_Lid"],Matrix.Translation((0,0,BASE_H)),"a_lid")
order=[0,3,1,4,2,5,0,1,3,5,4,2]
for k in range(NL):
    a=2*math.pi*k/NL
    place(parts["Leaf_%d_x2"%(order[k]+1)],Matrix.Translation((SLOT_R*math.cos(a),SLOT_R*math.sin(a),BASE_H+3-6))@Matrix.Rotation(a,4,'Z')@Rx@Matrix.Translation((0,0,-1.2)),"a_leaf%d"%k)
def frame(theta,pos):   # local z -> stem tangent in the YZ plane (theta>0 leans back to +Y)
    t=Vector((0,math.sin(theta),math.cos(theta))); n=Vector((0,math.cos(theta),-math.sin(theta))); b=Vector((-1,0,0))
    return Matrix(((n.x,b.x,t.x,pos.x),(n.y,b.y,t.y,pos.y),(n.z,b.z,t.z,pos.z),(0,0,0,1)))
pos=Vector((0,0,3.0)); th=0.0; joints=[]
for nm_,L,dth,foot in SEGS:
    Mf=frame(th,pos); place(parts[nm_],Mf,"a_"+nm_)
    # end point of the arc in local coords
    p=Vector((0,0,0)); N=96
    for i in range(1,N+1):
        s=L*i/N; pm=dth*(s-L/N/2)/L; p=p+Vector((math.sin(pm),0,math.cos(pm)))*(L/N)
    pos=Mf@p; th=th+dth; pos=pos+Vector((0,math.sin(th),math.cos(th)))*1.0; joints.append((pos.copy(),th))
for j,(jp,jt) in enumerate(joints):
    place(parts["Connector_x4"],frame(jt,jp-Vector((0,math.sin(jt),math.cos(jt)))*12.5),"a_con%d"%j)
t3=Vector((0,math.sin(th),math.cos(th))); pdir=Vector((0,-math.cos(th),math.sin(th)))
if pdir.y>0: pdir=-pdir
Rn=Matrix(((t3.x,pdir.x,0,0),(t3.y,pdir.y,0,0),(t3.z,pdir.z,0,0),(0,0,0,1))); zc=t3.cross(pdir)
for r_ in range(3): Rn[r_][2]=zc[r_]
Mn=Matrix.Translation(pos)@Rn@Matrix.Translation((0,0,-NECK_OFF))
place(parts["Neck"],Mn,"a_neck")
nend=Matrix.Translation(pos)@Rn@npath[-1]
H=Matrix.Translation(nend+Vector((0,-1,0)))@Rx
place(parts["Connector_x4"],Matrix.Translation(nend+Vector((0,11,0)))@Matrix.Rotation(math.pi/2,4,'X'),"a_con3")
place(parts["Head_Cup"],H,"a_cup"); place(parts["Hub_Plate"],H@Matrix.Translation((0,0,ZPL-PLATE_T)),"a_plate")
SUNF=ZPL+BOSS+GT
place(parts["Sun_Gear"],H@Matrix.Translation((0,0,ZPL+BOSS)),"a_sun")
place(parts["Crown_Post"],H@Matrix.Translation((0,0,SUNF+0.2)),"a_post")
place(parts["Stamen_Crown"],H@Matrix.Translation((0,0,SUNF+0.2+CROWN_Z)),"a_crown")
place(parts["Centre_Eye"],H@Matrix.Translation((0,0,SUNF+0.2+CROWN_Z+2.6)),"a_eye")
PETALS=[]
for i in range(NP):
    a=2*math.pi*i/NP; c,s=math.cos(a),math.sin(a); col=COL_A if i%2==0 else COL_B
    place(parts["Planet_A_x4" if i%2==0 else "Planet_B_x4"],H@Matrix.Translation((A*c,A*s,ZPL+BOSS))@Matrix.Rotation(a,4,'Z'),"a_planet%d"%i)
    zr=ZPL+BOSS+GT+col+ROOT_T/2
    Rm=Matrix(((-s,0,c,0),(c,0,s,0),(0,1,0,0),(0,0,0,1)))
    Mp=Matrix.Translation((A*c,A*s,zr))@Rm@Matrix.Translation((0,0,-11))
    po=place(parts["Petal_%d"%(i+1)],H@Mp,"a_petal%d"%i)
    place(parts["Cap_x8"],H@Matrix.Translation((A*c,A*s,ZPL+BOSS+GT+col+POST_H+CAP_GAP)),"a_cap%d"%i)
    PETALS.append((po,H,Mp,Vector((A*c,A*s,0)),i%2))
result_report=report

def _lc(lc):
    yield lc
    for ch in lc.children: yield from _lc(ch)
for lc in _lc(bpy.context.view_layer.layer_collection):
    if lc.name=="Scene Collection": continue
    lc.hide_viewport = lc.name!=AC
x=0
for k,o in parts.items(): o.location=(x,450,0); x+=110
from mathutils import Euler
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active; sp.clip_start=0.5; sp.clip_end=20000; sp.shading.type='SOLID'; r3=sp.region_3d
        r3.view_rotation=Euler((1.4,0,-0.5)).to_quaternion(); r3.view_location=Vector((0,-30,200)); r3.view_distance=950
result={"bad":{k:v for k,v in report.items() if v["nm"] or max(v["mm"])>100},"n_parts":len(parts),"files":len(os.listdir(EXPORT_DIR))}
