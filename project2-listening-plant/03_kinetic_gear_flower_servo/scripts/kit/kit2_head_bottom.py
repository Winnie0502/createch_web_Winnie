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
