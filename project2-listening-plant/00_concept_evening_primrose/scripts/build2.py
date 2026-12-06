import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, Euler
OUT = sys.argv[-1]; random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; col = sc.collection
sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='CENTIMETERS'; sc.unit_settings.scale_length=0.01

def leaf_mesh(name, L, W, n=6, droop=0.35, v=0.22, pleat=0.18):
    verts=[]; faces=[]
    for i in range(n+1):
        t=i/n
        w = W*0.5*(math.sin(math.pi*min(1,t*1.15))**0.85) if i not in (0,n) else 0
        y = L*t
        zc = -droop*L*t*t                      # arch: tip droops
        p = pleat*w*(1 if i%2 else -1)         # side-vein pleats (zigzag)
        if i in (0,n):
            verts.append((0,y,zc)); continue
        verts += [(-w,y,zc+v*w+p),(0,y,zc),(w,y,zc+v*w+p)]
    # index helpers
    def row(i):
        if i==0: return [0,0,0]
        if i==n: return [len(verts)-1]*3
        b=1+3*(i-1); return [b,b+1,b+2]
    for i in range(n):
        a=row(i); b=row(i+1)
        if i==0:
            faces += [(a[0],b[1],b[0]),(a[0],b[2],b[1])]
        elif i==n-1:
            faces += [(a[0],a[1],b[0]),(a[1],a[2],b[0])]
        else:
            faces += [(a[0],a[1],b[0]),(a[1],b[1],b[0]),(a[1],a[2],b[2]),(a[1],b[2],b[1])]
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    return me

def bez(p0,p1,p2,t): return p0*(1-t)**2+p1*2*(1-t)*t+p2*t*t
def bezd(p0,p1,p2,t): return (p1-p0)*2*(1-t)+(p2-p1)*2*t

def stem(name,p0,p1,p2,r0=0.38,r1=0.18,seg=14,sides=6):
    bm=bmesh.new(); rings=[]
    for i in range(seg+1):
        t=i/seg; c=bez(p0,p1,p2,t); tg=bezd(p0,p1,p2,t).normalized()
        side=tg.cross(Vector((0,0,1)));
        if side.length<1e-4: side=Vector((1,0,0))
        side.normalize(); up=side.cross(tg).normalized()
        r=r0+(r1-r0)*t; ring=[]
        for k in range(sides):
            a=2*math.pi*k/sides
            ring.append(bm.verts.new(c+side*math.cos(a)*r+up*math.sin(a)*r))
        rings.append(ring)
    for i in range(seg):
        for k in range(sides):
            bm.faces.new((rings[i][k],rings[i][(k+1)%sides],rings[i+1][(k+1)%sides],rings[i+1][k]))
    bm.faces.new(rings[-1]); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); col.objects.link(ob); return ob

# pot: tapered faceted hexagon
bm=bmesh.new(); h=7; rb=4.0; rt=5.4; S=7
bot=[bm.verts.new((rb*math.cos(2*math.pi*k/S+0.2),rb*math.sin(2*math.pi*k/S+0.2),0)) for k in range(S)]
top=[bm.verts.new((rt*math.cos(2*math.pi*k/S+0.2),rt*math.sin(2*math.pi*k/S+0.2),h)) for k in range(S)]
for k in range(S): bm.faces.new((bot[k],bot[(k+1)%S],top[(k+1)%S],top[k]))
bm.faces.new(list(reversed(bot)))
soil=[bm.verts.new((0.92*rt*math.cos(2*math.pi*k/S+0.2),0.92*rt*math.sin(2*math.pi*k/S+0.2),h-0.8)) for k in range(S)]
for k in range(S): bm.faces.new((top[k],top[(k+1)%S],soil[(k+1)%S],soil[k]))
bm.faces.new(soil)
me=bpy.data.meshes.new("Pot"); bm.to_mesh(me); bm.free(); pot=bpy.data.objects.new("Pot",me); col.objects.link(pot)

stems_def=[ # base, control, tip
 (Vector((0,0.5,6.2)),Vector((-2.5,0,24)),Vector((1.5,-0.5,40))),
 (Vector((-1.0,0,6.2)),Vector((-4,0,18)),Vector((-12,-1,29))),
 (Vector((1.0,0.3,6.2)),Vector((4,0,15)),Vector((12,-1,24))),
]
stems=[]; leaves=[]; li=0
leaf_plan=[ # stem index, t along stem, azimuth deg (0=+x right, 180=left, -90=front), elevation, length
 (0,0.35,200,25,15),(0,0.55,-20,30,14),(0,0.72,160,35,12.5),(0,0.86,10,45,11),(0,1.0,95,70,9),
 (1,0.45,150,15,13),(1,0.72,210,25,11.5),(1,1.0,175,45,9.5),
 (2,0.40,30,10,13),(2,0.70,-25,25,11.5),(2,1.0,5,40,9.5),
 (0,0.20,-100,5,12),(1,0.25,-120,0,11),
]
for si,(a,b,c) in enumerate(stems_def): stems.append(stem(f"Stem_{'ABC'[si]}",a,b,c))
for (si,t,az,el,L) in leaf_plan:
    a,b,c=stems_def[si]; P=bez(a,b,c,t)
    az=math.radians(az); el=math.radians(el)
    fwd=Vector((math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el))).normalized()
    tgt=Vector((0,-1,0.7)); up=(tgt-fwd*fwd.dot(tgt)).normalized(); side=fwd.cross(up).normalized()
    M=Matrix(((side.x,fwd.x,up.x),(side.y,fwd.y,up.y),(side.z,fwd.z,up.z))).to_4x4()
    li+=1; name=f"Leaf_{li:02d}"
    ob=bpy.data.objects.new(name,leaf_mesh(name,L,L*0.52,droop=0.22+random.uniform(-0.04,0.06),pleat=0.12))
    ob.matrix_world=Matrix.Translation(P)@M; col.objects.link(ob); leaves.append(ob)

bpy.ops.wm.save_as_mainfile(filepath=OUT+"/paper_plant_v2.blend")
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.fbx(filepath=OUT+"/paper_plant_v2.fbx", use_selection=True, apply_unit_scale=True)

def mat(name,colr,emit=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*colr,1); p.inputs["Roughness"].default_value=0.95
    if emit: p.inputs["Emission Color"].default_value=(*colr,1); p.inputs["Emission Strength"].default_value=emit
    return m
paper=mat("Paper",(0.88,0.87,0.84))
for o in sc.objects: o.data.materials.append(paper)
w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.015,0.016,0.02,1)
# floor
bpy.ops.mesh.primitive_plane_add(size=300,location=(0,0,0)); fl=bpy.context.object; fl.data.materials.append(mat("Floor",(0.05,0.05,0.055)))
cd=bpy.data.cameras.new("Cam"); cam=bpy.data.objects.new("Cam",cd); col.objects.link(cam); sc.camera=cam
cam.location=(22,-92,52); cd.lens=64
tgtE=bpy.data.objects.new('Aim',None); col.objects.link(tgtE); tgtE.location=(0,0,23)
c=cam.constraints.new('TRACK_TO'); c.target=tgtE
ld=bpy.data.lights.new("Projector","SPOT"); ld.spot_size=math.radians(40); ld.spot_blend=0.4
pj=bpy.data.objects.new("Projector",ld); col.objects.link(pj); pj.location=(-8,-80,34); c2=pj.constraints.new('TRACK_TO'); c2.target=tgtE
fd=bpy.data.lights.new("Rim","AREA"); fd.energy=1500; fd.size=40; rim=bpy.data.objects.new("Rim",fd); col.objects.link(rim)
rim.location=(30,40,60); rim.rotation_euler=Euler((math.radians(-40),math.radians(30),0))
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='CPU'
sc.render.resolution_x=1000; sc.render.resolution_y=1250; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
def render(fn): sc.render.filepath=OUT+"/"+fn; bpy.ops.render.render(write_still=True)
ld.energy=90000; render("v2_1_white_paper.png")
greens=[(0.10,0.70,0.22),(0.22,0.80,0.12),(0.05,0.60,0.32),(0.30,0.85,0.10),(0.12,0.66,0.26)]
ld.energy=60000
for i,o in enumerate(leaves):
    o.data.materials.clear(); o.data.materials.append(mat(f"G{i}",greens[i%5],emit=0.18))
render("v2_2_healthy_glow.png")
for i,o in enumerate(leaves):
    o.data.materials.clear(); g=[0.30,0.12,0.22,0.06][i%4]
    o.data.materials.append(mat(f"Gr{i}",(g,g,g),emit=0.12 if g>0.1 else 0.0))
ld.energy=35000; render("v2_3_fading_grey.png")
