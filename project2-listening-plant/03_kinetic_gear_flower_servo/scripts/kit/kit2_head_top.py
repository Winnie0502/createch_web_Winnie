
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
