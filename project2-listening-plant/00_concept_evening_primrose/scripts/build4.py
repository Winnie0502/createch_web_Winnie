import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
OUT=sys.argv[-1]; random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; col=sc.collection
sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='CENTIMETERS'; sc.unit_settings.scale_length=0.01

def mat(name,c,emit=0.0,ec=None,rough=0.8,trans=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1); p.inputs["Roughness"].default_value=rough
    if trans: p.inputs["Transmission Weight"].default_value=trans
    if emit: p.inputs["Emission Color"].default_value=(*(ec or c),1); p.inputs["Emission Strength"].default_value=emit
    return m
M_PETAL=mat("Petal",(1.0,0.82,0.22),emit=0.9,ec=(1.0,0.78,0.18),rough=0.6)
M_CENTRE=mat("Centre",(0.80,0.95,0.30),emit=5.0)
M_STEM=mat("Stem",(0.30,0.52,0.50),emit=0.25,ec=(0.35,0.65,0.62))
M_LEAF=mat("Leaf",(0.32,0.55,0.52),emit=0.3,ec=(0.35,0.62,0.58))
M_LEAF_DRY=mat("LeafDry",(0.45,0.32,0.28),emit=0.12,ec=(0.55,0.35,0.30))
M_BUD=mat("Bud",(0.35,0.62,0.55),emit=0.6,ec=(0.5,0.8,0.6))
M_BUDY=mat("BudY",(0.9,0.85,0.45),emit=2.0,ec=(1.0,0.9,0.45))

def obj_from_bm(name,bm,mats,smooth=True,subd=1):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    ob=bpy.data.objects.new(name,me); col.objects.link(ob)
    if subd: md=ob.modifiers.new("Subd",'SUBSURF'); md.levels=subd; md.render_levels=subd
    return ob

def frame_z(ax):
    ax=ax.normalized(); ref=Vector((0,-1,0)) if abs(ax.y)<0.9 else Vector((1,0,0))
    x=ref.cross(ax).normalized(); y=ax.cross(x)
    return Matrix(((x.x,y.x,ax.x),(x.y,y.y,ax.y),(x.z,y.z,ax.z))).to_4x4()

def grid(bm, f, nu, nv, M, mi=0):
    vs=[[bm.verts.new(M@Vector(f(i/nu,j/nv))) for i in range(nu+1)] for j in range(nv+1)]
    for j in range(nv):
        for i in range(nu):
            fc=bm.faces.new((vs[j][i],vs[j][i+1],vs[j+1][i+1],vs[j+1][i])); fc.material_index=mi

# ---- smooth petal: broad, notched, cupped with ruffled rim ----
def petal_f(L,W,cup,ruff,seed):
    rr=random.Random(seed)
    ph=rr.uniform(0,6)
    def f(u,v):
        s=u*2-1
        w=W*0.5*(0.18+0.82*math.sin(min(1,v*1.05)*math.pi*0.55)**0.7)
        notch=0.10*L*max(0,1-abs(s)*3.0)*v**6
        y=L*v - notch*(1 if v>0.85 else 0)
        y=L*min(v,1.0)*(1-0.12*(s*s)*v**4)-notch
        x=s*w
        z=cup*L*v*v + 0.10*L*(s*s)*v + ruff*L*v**3*math.sin(s*7+ph)
        return (x,y,z)
    return f

def flower(name,pos,ax,size,open_=1.0):
    bm=bmesh.new(); A=Matrix.Translation(pos)@frame_z(ax)
    L=size; cup=0.22+0.7*(1-open_); tilt=math.radians(16+55*(1-open_))
    for k in range(4):
        R=A@Matrix.Rotation(math.radians(90*k+random.uniform(-6,6)),4,'Z')@Matrix.Rotation(tilt,4,'X')@Matrix.Translation((0,0.15,0.02*k))
        grid(bm,petal_f(L,L*1.15,cup,0.03,hash(name)+k),6,8,R,0)
    # hypanthium tube
    if open_>0.3:
        # stamens: 8 filaments + anthers
        for k in range(8):
            a=math.radians(45*k+22); d=Vector((math.cos(a),math.sin(a),0))
            base=Vector((0,0,0.1)); tip=d*L*0.32+Vector((0,0,L*0.38))
            sd=d.cross(Vector((0,0,1)))*0.06
            grid(bm,lambda u,v,b=base,t=tip,s=sd:tuple(b.lerp(t,v)+s*(u*2-1)),1,3,A,1)
            an=tip; grid(bm,lambda u,v,c=an,s=sd*3,d=d:tuple(c+s*1.6*(u*2-1)+d*0.55*(v*2-1)),1,1,A,1)
        # style + cross stigma
        sty=Vector((0,0,L*0.55))
        grid(bm,lambda u,v:(0.07*(u*2-1),0,L*0.55*v),1,3,A,1)
        for k in range(4):
            a=math.radians(90*k); d=Vector((math.cos(a),math.sin(a),0.35)); sd=Vector((-math.sin(a),math.cos(a),0))*0.09
            grid(bm,lambda u,v,d=d,s=sd:tuple(sty+d*L*0.18*v+s*(u*2-1)*(1-v*0.6)),1,3,A,1)
    return obj_from_bm(name,bm,[M_PETAL,M_CENTRE],subd=1)

def bud(name,pos,ax,L,yellow=False):
    bm=bmesh.new(); A=Matrix.Translation(pos)@frame_z(ax)
    def f(u,v):
        a=u*2*math.pi; r=L*0.14*math.sin(min(1,v)*math.pi)**0.8*(1-0.5*v)
        return (r*math.cos(a),r*math.sin(a),L*v)
    grid(bm,f,8,8,A,0)
    return obj_from_bm(name,bm,[M_BUDY if yellow else M_BUD],subd=1)

def leaf(name,pos,fwd,L,W,dry=False):
    fwd=fwd.normalized(); tgt=Vector((0,-1,0.6)); up=(tgt-fwd*fwd.dot(tgt)).normalized(); sd=fwd.cross(up)
    M=Matrix.Translation(pos)@Matrix(((sd.x,fwd.x,up.x),(sd.y,fwd.y,up.y),(sd.z,fwd.z,up.z))).to_4x4()
    tw=random.uniform(-0.6,0.6); dr=random.uniform(0.15,0.35)
    def f(u,v):
        s=u*2-1; w=W*0.5*math.sin(v*math.pi)**0.7*(1-0.3*v)
        ang=tw*v
        x=s*w*math.cos(ang); z=s*w*math.sin(ang)+0.25*w*s*s - dr*L*v*v
        return (x,L*v,z)
    bm=bmesh.new(); grid(bm,f,2,10,M,0)
    return obj_from_bm(name,bm,[M_LEAF_DRY if dry else M_LEAF],subd=1)

def stem(name,pts,r0,r1):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=1.0; cu.bevel_resolution=2
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for i,(bp,p) in enumerate(zip(sp.bezier_points,pts)):
        bp.co=p; bp.handle_left_type=bp.handle_right_type='AUTO'; bp.radius=r0+(r1-r0)*i/(len(pts)-1)
    ob=bpy.data.objects.new(name,cu); col.objects.link(ob); cu.materials.append(M_STEM)
    return ob, sp

def along(pts,t):
    n=len(pts)-1; x=t*n; i=min(int(x),n-1); f=x-i
    p=pts[i].lerp(pts[i+1],f); d=(pts[i+1]-pts[i]).normalized(); return p,d

# ---- the clump ----
stems=[]; flowers=[]; buds=[]; leaves=[]
N=11
for s in range(N):
    a=random.uniform(0,2*math.pi); spread=random.uniform(0.15,0.55)
    H=random.uniform(32,58); lean=Vector((math.cos(a)*spread, math.sin(a)*spread*0.5,1)).normalized()
    base=Vector((random.uniform(-1.2,1.2),random.uniform(-0.8,0.8),0))
    bend=Vector((random.uniform(-3,3),random.uniform(-2,1),0))
    pts=[base+lean*H*t+bend*math.sin(t*math.pi)*0.8+Vector((0,0,0)) for t in (0,0.25,0.5,0.75,1.0)]
    ob,_=stem(f"Stem_{s+1:02d}",pts,0.22,0.12); stems.append(ob)
    tip,d=along(pts,1.0)
    if s<8:
        ax=(d*0.45+Vector((random.uniform(-0.5,0.5),-1.0,0.35))).normalized()
        flowers.append(flower(f"Flower_{len(flowers)+1:02d}",tip+d*0.3,ax,random.uniform(4.2,5.4),1.0 if s<7 else 0.35))
    else:
        buds.append(bud(f"Bud_{len(buds)+1:02d}",tip,d,random.uniform(2.6,3.4),yellow=(s==9)))
    # side buds
    for k in range(random.randint(0,2)):
        t=random.uniform(0.6,0.9); p,dd=along(pts,t); side=Vector((random.uniform(-1,1),random.uniform(-0.6,0.2),0)).normalized()
        sp=[p,p+side*2.5+Vector((0,0,2.5)),p+side*4+Vector((0,0,6))]
        o,_=stem(f"Stem_{s+1:02d}_b{k}",sp,0.12,0.08); stems.append(o)
        buds.append(bud(f"Bud_{len(buds)+1:02d}",sp[-1],(sp[-1]-sp[-2]),random.uniform(1.8,2.6),yellow=random.random()<0.3))
    # leaves
    nl=random.randint(3,5)
    for k in range(nl):
        t=0.08+0.6*k/nl+random.uniform(0,0.05); p,dd=along(pts,t)
        az=random.uniform(0,2*math.pi); out=Vector((math.cos(az),0.5*math.sin(az)-0.2,0)).normalized()
        fwd=(out*1.0+dd*random.uniform(0.6,1.4)).normalized()
        Lf=random.uniform(9,15)*(1.1-t); leaves.append(leaf(f"Leaf_{len(leaves)+1:02d}",p,fwd,Lf,Lf*0.16,dry=(t<0.2 and random.random()<0.45)))
# basal leaves
for k in range(7):
    az=math.radians(-160+k*50+random.uniform(-10,10)); out=Vector((math.cos(az),0.5*math.sin(az)-0.3,0)).normalized()
    leaves.append(leaf(f"Leaf_{len(leaves)+1:02d}",Vector((0,0,0.5)),(out+Vector((0,0,1.3))).normalized(),random.uniform(14,20),2.2,dry=(k%3==0)))

# convert stems (curves) to mesh for export
bpy.ops.object.select_all(action='DESELECT')
for o in stems: o.select_set(True)
bpy.context.view_layer.objects.active=stems[0]; bpy.ops.object.convert(target='MESH')
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/evening_primrose_v2.blend")
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=OUT+"/evening_primrose_v2.fbx",use_selection=True,apply_unit_scale=True,use_mesh_modifiers=True)

# ---- atmosphere ----
w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.004,0.008,0.02,1)
bg=mat("Backdrop",(0.02,0.04,0.07))
nt=bg.node_tree; p=nt.nodes["Principled BSDF"]; nz=nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=2.5; nz.inputs["Detail"].default_value=8
cr=nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color=(0.002,0.004,0.012,1); cr.color_ramp.elements[1].color=(0.025,0.05,0.085,1)
nt.links.new(nz.outputs["Fac"],cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"],p.inputs["Base Color"])
nt.links.new(cr.outputs["Color"],p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value=0.6
bpy.ops.mesh.primitive_plane_add(size=300,location=(0,40,30),rotation=(math.radians(90),0,0)); bpy.context.object.data.materials.append(bg)
aim=bpy.data.objects.new("Aim",None); col.objects.link(aim); aim.location=(0,0,33)
cd=bpy.data.cameras.new("Cam"); cam=bpy.data.objects.new("Cam",cd); col.objects.link(cam); sc.camera=cam
cam.location=(0,-120,30); cd.lens=50; cam.constraints.new('TRACK_TO').target=aim
ld=bpy.data.lights.new("Key","AREA"); ld.energy=4000; ld.size=50; key=bpy.data.objects.new("Key",ld); col.objects.link(key); key.location=(-20,-60,60); key.constraints.new('TRACK_TO').target=aim
sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.cycles.device='CPU'
try: sc.cycles.use_denoising=True
except Exception: pass
sc.render.resolution_x=900; sc.render.resolution_y=1200
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Base Contrast'
sc.render.image_settings.file_format='PNG'
def render(fn): sc.render.filepath=OUT+"/"+fn; bpy.ops.render.render(write_still=True)
render("ep2_glow_raw.png")
# fading version: dim flowers, grey leaves
M_PETAL.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=0.25
M_PETAL.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.35,0.35,0.33,1)
M_PETAL.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value=(0.6,0.6,0.58,1)
M_CENTRE.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=0.2
for m in (M_LEAF,M_STEM,M_BUD,M_BUDY):
    pp=m.node_tree.nodes["Principled BSDF"]; pp.inputs["Base Color"].default_value=(0.2,0.2,0.2,1); pp.inputs["Emission Strength"].default_value=0.05
render("ep2_fade_raw.png")
