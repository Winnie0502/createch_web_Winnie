import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, Euler
OUT=sys.argv[-1]; random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; col=sc.collection
sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='CENTIMETERS'; sc.unit_settings.scale_length=0.01

def frame(fwd, tgt=Vector((0,-1,0.7))):
    """local y -> fwd, local z -> roughly toward tgt (front)"""
    fwd=fwd.normalized(); up=(tgt-fwd*fwd.dot(tgt))
    if up.length<1e-4: up=Vector((0,0,1))-fwd*fwd.z
    up.normalize(); side=fwd.cross(up).normalized()
    return Matrix(((side.x,fwd.x,up.x),(side.y,fwd.y,up.y),(side.z,fwd.z,up.z))).to_4x4()

def axis_frame(ax):
    """local z -> ax"""
    ax=ax.normalized(); ref=Vector((0,-1,0)) if abs(ax.y)<0.9 else Vector((1,0,0))
    x=ref.cross(ax).normalized(); y=ax.cross(x)
    return Matrix(((x.x,y.x,ax.x),(x.y,y.y,ax.y),(x.z,y.z,ax.z))).to_4x4()

def add_mesh(bm, verts, faces, M, mat_index=0):
    vs=[bm.verts.new(M@Vector(v)) for v in verts]
    for f in faces:
        try: fc=bm.faces.new([vs[i] for i in f]); fc.material_index=mat_index
        except ValueError: pass

# ---------- leaf: lanceolate, centre fold, gentle side pleats ----------
def leaf_geo(L, W, n=6, droop=0.18, v=0.20, pleat=0.08):
    verts=[]; faces=[]
    rows=[]
    for i in range(n+1):
        t=i/n; y=L*t; zc=-droop*L*t*t
        if i==0 or i==n: rows.append([len(verts)]); verts.append((0,y,zc)); continue
        w=W*0.5*(math.sin(math.pi*t**0.8))**0.9
        p=pleat*w*(1 if i%2 else -1)
        rows.append([len(verts),len(verts)+1,len(verts)+2])
        verts += [(-w,y,zc+v*w+p),(0,y,zc),(w,y,zc+v*w+p)]
    for i in range(n):
        a,b=rows[i],rows[i+1]
        if len(a)==1: faces += [(a[0],b[1],b[0]),(a[0],b[2],b[1])]
        elif len(b)==1: faces += [(a[0],a[1],b[0]),(a[1],a[2],b[0])]
        else: faces += [(a[0],a[1],b[0]),(a[1],b[1],b[0]),(a[1],a[2],b[2]),(a[1],b[2],b[1])]
    return verts,faces

# ---------- petal: broad, notched (obcordate), cupped ----------
def petal_geo(L, W, cup=0.35, fold=0.12):
    # rows along y: (left, mid, right); last row has the notch
    ts=[0.0,0.3,0.6,0.85]
    verts=[(0,0,0)]; rows=[[0]]
    for t in ts[1:]:
        w=W*0.5*(0.30+0.70*t**0.7); y=L*t; z=cup*L*t*t
        rows.append([len(verts),len(verts)+1,len(verts)+2])
        verts += [(-w,y,z+fold*w*0.3),(0,y,z-fold*L*0.1),(w,y,z+fold*w*0.3)]
    zt=cup*L
    top=[len(verts)+k for k in range(5)]
    verts += [(-W*0.48,L*0.93,zt),(-W*0.26,L*1.03,zt),(0,L*0.95,zt-fold*L*0.1),(W*0.26,L*1.03,zt),(W*0.48,L*0.93,zt)]
    faces=[(0,rows[1][1],rows[1][0]),(0,rows[1][2],rows[1][1])]
    for i in (1,2):
        a,b=rows[i],rows[i+1]
        faces += [(a[0],a[1],b[0]),(a[1],b[1],b[0]),(a[1],a[2],b[2]),(a[1],b[2],b[1])]
    a=rows[3]
    faces += [(a[0],a[1],top[1]),(a[0],top[1],top[0]),(a[1],top[2],top[1]),(a[1],top[3],top[2]),(a[1],a[2],top[3]),(a[2],top[4],top[3])]
    return verts,faces

def flower(name, pos, axis, size, openness=1.0):
    bm=bmesh.new(); A=Matrix.Translation(pos)@axis_frame(axis)
    # short tube (hypanthium) behind the flower
    tube=[]; 
    for k in range(5):
        a=2*math.pi*k/5
        tube.append((0.25*math.cos(a),0.25*math.sin(a),-size*0.5)); tube.append((0.35*math.cos(a),0.35*math.sin(a),0))
    add_mesh(bm,tube,[(2*k,2*((k+1)%5),2*((k+1)%5)+1,2*k+1) for k in range(5)],A,2)
    cup=0.20+0.5*(1-openness); beta=math.radians(12+55*(1-openness)); L=size*0.6
    for k in range(4):
        v,f=petal_geo(L,L*1.5,cup=cup)
        add_mesh(bm,v,f,A@Matrix.Rotation(math.radians(90*k+45),4,'Z')@Matrix.Rotation(beta,4,'X')@Matrix.Translation((0,0.2,0.04*k)),0)
    if openness>0.5:
        # cross-shaped stigma + a few stamens (paper strips)
        for k in range(4):
            a=math.radians(90*k); d=Vector((math.cos(a),math.sin(a),0))
            p0=Vector((0,0,size*0.18)); p1=p0+d*size*0.12+Vector((0,0,size*0.04)); s=d.cross(Vector((0,0,1)))*0.12
            add_mesh(bm,[p0-s,p0+s,p1+s,p1-s],[(0,1,2,3)],A,1)
        add_mesh(bm,[(-0.1,0,0),(0.1,0,0),(0.1,0,size*0.18),(-0.1,0,size*0.18)],[(0,1,2,3)],A,1)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); col.objects.link(ob); return ob

def bud(name,pos,axis,L,yellow=False):
    bm=bmesh.new(); A=Matrix.Translation(pos)@axis_frame(axis); S=5; r=L*0.16
    v=[(0,0,0)]+[(r*math.cos(2*math.pi*k/S),r*math.sin(2*math.pi*k/S),L*0.45) for k in range(S)]+[(0,0,L)]
    f=[(0,(k+1)%S+1,k+1) for k in range(S)]+[(k+1,(k+1)%S+1,S+1) for k in range(S)]
    add_mesh(bm,v,f,A,1 if yellow else 2)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); col.objects.link(ob); return ob

def bez(p0,p1,p2,t): return p0*(1-t)**2+p1*2*(1-t)*t+p2*t*t
def bezd(p0,p1,p2,t): return (p1-p0)*2*(1-t)+(p2-p1)*2*t
def stem(name,p0,p1,p2,r0,r1,seg=16,S=6):
    bm=bmesh.new(); rings=[]
    for i in range(seg+1):
        t=i/seg; c=bez(p0,p1,p2,t); tg=bezd(p0,p1,p2,t).normalized()
        sd=tg.cross(Vector((0,1,0))).normalized(); up=sd.cross(tg).normalized(); r=r0+(r1-r0)*t
        rings.append([bm.verts.new(c+sd*math.cos(2*math.pi*k/S)*r+up*math.sin(2*math.pi*k/S)*r) for k in range(S)])
    for i in range(seg):
        for k in range(S): bm.faces.new((rings[i][k],rings[i][(k+1)%S],rings[i+1][(k+1)%S],rings[i+1][k]))
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); col.objects.link(ob); return ob

# ---------- the plant ----------
main=(Vector((0,0,0)),Vector((-1.5,0,25)),Vector((0.5,-0.5,50)))
branchL=(bez(*main,0.42),bez(*main,0.42)+Vector((-6,0,6)),bez(*main,0.42)+Vector((-10,-1,18)))
branchR=(bez(*main,0.50),bez(*main,0.50)+Vector((5,0,5)),bez(*main,0.50)+Vector((9,-1,15)))
stems=[stem("Stem_Main",*main,0.55,0.28),stem("Stem_Left",*branchL,0.3,0.18),stem("Stem_Right",*branchR,0.3,0.18)]

leaves=[]; flowers=[]; buds=[]
GA=137.5
# leaves on main stem: big at bottom, smaller up
for i in range(10):
    t=0.05+0.62*i/9; P=bez(*main,t)
    az=math.radians(200+GA*i)
    # bias toward the front: squash the y-component of the direction
    d=Vector((math.cos(az),0.45*math.sin(az)-0.25,0)); d.normalize()
    el=math.radians(20+20*t)
    fwd=Vector((d.x*math.cos(el),d.y*math.cos(el),math.sin(el)))
    L=14-8*t; ob=bpy.data.objects.new(f"Leaf_{i+1:02d}",bpy.data.meshes.new(f"Leaf_{i+1:02d}"))
    v,f=leaf_geo(L,L*0.30,droop=0.20+random.uniform(-0.05,0.05)); ob.data.from_pydata(v,[],f)
    ob.matrix_world=Matrix.Translation(P)@frame(fwd); col.objects.link(ob); leaves.append(ob)
# small leaves on branches
for j,(br,sgn) in enumerate([(branchL,-1),(branchR,1)]):
    for k,t in enumerate([0.35,0.7]):
        P=bez(*br,t); fwd=Vector((sgn*0.8,-0.3,0.5))
        ob=bpy.data.objects.new(f"Leaf_{len(leaves)+1:02d}",bpy.data.meshes.new(f"Leaf_{len(leaves)+1:02d}"))
        v,f=leaf_geo(6.5-k,2.0); ob.data.from_pydata(v,[],f)
        ob.matrix_world=Matrix.Translation(P)@frame(fwd); col.objects.link(ob); leaves.append(ob)

# flowers: cluster near the top of the main stem, facing up/front
fplan=[ (0.72,-50,7.4,1.0),(0.79,35,7.6,1.0),(0.86,-150,7.0,1.0),(0.91,120,6.4,0.9),(0.96,-15,5.6,0.4) ]
for i,(t,az,s,op) in enumerate(fplan):
    P=bez(*main,t); a=math.radians(az)
    out=Vector((math.cos(a),0.4*math.sin(a),0)).normalized()
    pos=P+out*s*0.75+Vector((0,-1.0,1.0))
    axis=out*0.4+Vector((0,-1.0,0.6))
    flowers.append(flower(f"Flower_{i+1:02d}",pos,axis,s,op))
# flowers on side branches
for j,(br,sgn) in enumerate([(branchL,-1),(branchR,1)]):
    P=bez(*br,1.0); flowers.append(flower(f"Flower_{len(flowers)+1:02d}",P+Vector((0,0,0.5)),Vector((sgn*0.5,-1.0,0.6)),5.6,1.0))
# buds: spike at the top + a few below flowers
tip=bez(*main,1.0)
for k in range(6):
    a=math.radians(60*k+15); ax=Vector((0.45*math.cos(a),0.45*math.sin(a)-0.1,1))
    buds.append(bud(f"Bud_{k+1:02d}",tip+Vector((0.4*math.cos(a),0.4*math.sin(a),-1.2+0.25*k)),ax,3.2-0.25*k,yellow=(k in (1,4))))
for k,(t,az) in enumerate([(0.70,160),(0.83,-80),(0.89,20)]):
    P=bez(*main,t); a=math.radians(az); ax=Vector((math.cos(a),0.5*math.sin(a),0.9))
    buds.append(bud(f"Bud_{len(buds)+1:02d}",P,ax,3.6,yellow=(k==1)))

# base: low faceted pot
bm=bmesh.new(); S=7; h=5; rb=4.0; rt=5.2
bot=[bm.verts.new((rb*math.cos(2*math.pi*k/S),rb*math.sin(2*math.pi*k/S),-h)) for k in range(S)]
top=[bm.verts.new((rt*math.cos(2*math.pi*k/S),rt*math.sin(2*math.pi*k/S),0)) for k in range(S)]
for k in range(S): bm.faces.new((bot[k],bot[(k+1)%S],top[(k+1)%S],top[k]))
bm.faces.new(top); bm.faces.new(list(reversed(bot)))
me=bpy.data.meshes.new("Pot"); bm.to_mesh(me); bm.free(); pot=bpy.data.objects.new("Pot",me); col.objects.link(pot)
for o in col.objects: o.location.z+=5

# ---------- materials (slots: 0 petal, 1 centre/yellow, 2 green) ----------
def mat(name,c,emit=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1); p.inputs["Roughness"].default_value=0.95
    if emit: p.inputs["Emission Color"].default_value=(*c,1); p.inputs["Emission Strength"].default_value=emit
    return m
def set_all(petal,centre,green,stemc,leafc,potc):
    for o in flowers+buds:
        o.data.materials.clear(); [o.data.materials.append(m) for m in (petal,centre,green)]
    for o in stems: o.data.materials.clear(); o.data.materials.append(stemc)
    for o in leaves: o.data.materials.clear(); o.data.materials.append(leafc if not isinstance(leafc,list) else leafc[leaves.index(o)%len(leafc)])
    pot.data.materials.clear(); pot.data.materials.append(potc)

paper=mat("Paper",(0.88,0.87,0.84))
set_all(paper,paper,paper,paper,paper,paper)
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/evening_primrose.blend")
for o in col.objects: o.select_set(True)
bpy.ops.export_scene.fbx(filepath=OUT+"/evening_primrose.fbx",use_selection=True,apply_unit_scale=True)

# ---------- render setup ----------
w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.012,0.013,0.018,1)
bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.data.materials.append(mat("Floor",(0.04,0.04,0.045)))
aim=bpy.data.objects.new("Aim",None); col.objects.link(aim); aim.location=(0,0,33)
cd=bpy.data.cameras.new("Cam"); cam=bpy.data.objects.new("Cam",cd); col.objects.link(cam); sc.camera=cam
cam.location=(18,-110,58); cd.lens=58; cam.constraints.new('TRACK_TO').target=aim
ld=bpy.data.lights.new("Projector","SPOT"); ld.spot_size=math.radians(35); ld.spot_blend=0.5
pj=bpy.data.objects.new("Projector",ld); col.objects.link(pj); pj.location=(-10,-95,45); pj.constraints.new('TRACK_TO').target=aim
rd=bpy.data.lights.new("Rim","AREA"); rd.energy=2500; rd.size=40; rim=bpy.data.objects.new("Rim",rd); col.objects.link(rim); rim.location=(35,45,80); rim.constraints.new('TRACK_TO').target=aim
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='CPU'
sc.render.resolution_x=1000; sc.render.resolution_y=1300
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
def render(fn): sc.render.filepath=OUT+"/"+fn; bpy.ops.render.render(write_still=True)

ld.energy=150000; render("ep_1_white_paper.png")
greens=[mat(f"G{i}",c,0.15) for i,c in enumerate([(0.10,0.55,0.20),(0.16,0.62,0.14),(0.07,0.50,0.26),(0.20,0.66,0.12)])]
set_all(mat("Petal",(1.0,0.80,0.04),0.5),mat("Centre",(0.85,0.95,0.35),0.4),mat("Bud",(0.25,0.62,0.22),0.15),
        mat("StemG",(0.25,0.55,0.25),0.1),greens,mat("PotP",(0.75,0.74,0.70)))
ld.energy=90000; render("ep_2_healthy_glow.png")
greys=[mat(f"Gy{i}",(g,g,g),0.04) for i,g in enumerate([0.22,0.12,0.18,0.08])]
set_all(mat("PetalGrey",(0.30,0.29,0.27),0.06),mat("CentreGrey",(0.2,0.2,0.2)),mat("BudGrey",(0.14,0.14,0.14)),
        mat("StemGrey",(0.25,0.25,0.25)),greys,mat("PotP2",(0.5,0.5,0.5)))
ld.energy=50000; render("ep_3_fading_grey.png")
