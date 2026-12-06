import numpy as np, math, json
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely import affinity

def spine(L, bend, sway, curl, n=200):
    u=np.linspace(0,1,n)
    # heading angle grows -> elegant sweep, curl tightens near tip
    ang = bend*u + sway*np.sin(np.pi*u) + curl*u**4
    ds = L/(n-1)
    x=np.concatenate([[0],np.cumsum(np.cos(ang[:-1])*ds)])
    y=np.concatenate([[0],np.cumsum(np.sin(ang[:-1])*ds)])
    return u,np.stack([x,y],1),ang

def ribbon(pts,ang,w):
    nrm=np.stack([-np.sin(ang),np.cos(ang)],1)
    L=pts+nrm*w[:,None]; R=pts-nrm*w[:,None]
    return Polygon(np.vstack([R,L[::-1]])).buffer(0)

def smooth(p,r=1.0): return p.buffer(r).buffer(-2*r).buffer(r)

def petal(cfg):
    u,P,ang=spine(cfg['L'],cfg['bend'],cfg['sway'],cfg['curl'])
    wmax=cfg['w']; tip=1.35
    w = 7.5 + (wmax-7.5)*np.sin(np.clip((u-0.08)/0.55,0,1)*np.pi/2)
    w = np.where(u>cfg['taper'], tip+(w-tip)*np.clip(np.cos((u-cfg['taper'])/(1-cfg['taper'])*np.pi/2),0,1)**1.1, w)
    body=ribbon(P,ang,w)
    shapes=[body, Point(0,0).buffer(8,64)]
    # mutant extras
    for (u0,side,length,turn,wid) in cfg.get('branches',[]):
        i=int(u0*199); a0=ang[i]+side*math.radians(55)
        n=60; t=np.linspace(0,1,n); a=a0+side*turn*t**1.5
        q=[P[i]]; 
        for k in range(1,n): q.append(q[-1]+np.array([math.cos(a[k]),math.sin(a[k])])*length/n)
        q=np.array(q); ww=wid*(1-t)+1.3*t
        shapes.append(ribbon(q,a,ww))
    for (u0,side,h,n_) in cfg.get('spikes',[]):
        for k in range(n_):
            i=int((u0+k*0.045)*199); nr=np.array([-math.sin(ang[i]),math.cos(ang[i])])*side
            tg=np.array([math.cos(ang[i]),math.sin(ang[i])])
            base=P[i]+nr*w[i]*0.8
            shapes.append(Polygon([base-tg*3.2,base+tg*3.2,base+nr*h+tg*4.5]))
    out=unary_union(shapes)
    # big eroded windows: inner offset of the blade, split by bridges
    holes=[]
    for (u0,u1) in cfg['windows']:
        i0,i1=int(u0*199),int(u1*199)
        uu=np.linspace(0,1,i1-i0)
        wi=np.maximum(w[i0:i1]-3.3,0.01)*np.sin(np.pi*uu)**0.55
        h=ribbon(P[i0:i1],ang[i0:i1],wi).buffer(-0.8).buffer(0.8)
        holes.append(h)
    for (u0,r) in cfg.get('dots',[]):
        i=int(u0*199); holes.append(Point(P[i]).buffer(r,32))
    out=out.difference(unary_union(holes)) if holes else out
    out=smooth(out,0.6)
    sq=Polygon([(-3.2,-3.2),(3.2,-3.2),(3.2,3.2),(-3.2,3.2)])
    out=out.difference(sq)
    return out

CFG=[
 dict(name="P1_flame",  L=128,bend=0.35,sway=0.30,curl=0.55,w=12,taper=0.58,windows=[(0.12,0.40),(0.43,0.62)]),
 dict(name="P2_branch", L=124,bend=-0.25,sway=-0.35,curl=-0.6,w=11.5,taper=0.6,windows=[(0.12,0.58)],
      branches=[(0.45,1,40,1.0,4.2)]),
 dict(name="P3_saw",    L=120,bend=0.15,sway=0.45,curl=0.7,w=12.5,taper=0.56,windows=[(0.12,0.32),(0.35,0.55)],
      spikes=[(0.28,1,5.5,6)]),
 dict(name="P4_twin",   L=118,bend=-0.15,sway=0.35,curl=-0.75,w=12,taper=0.58,windows=[(0.13,0.56)],
      branches=[(0.60,-1,36,-0.9,3.6)]),
 dict(name="P5_eyes",   L=126,bend=0.3,sway=-0.3,curl=0.5,w=12.5,taper=0.62,windows=[(0.11,0.27),(0.30,0.45),(0.48,0.62)]),
 dict(name="P6_claw",   L=112,bend=-0.45,sway=0.15,curl=-0.9,w=13,taper=0.55,windows=[(0.13,0.50)],
      spikes=[(0.26,-1,5,5)], branches=[(0.33,1,30,0.9,3.5)]),
]
if __name__=="__main__":
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,6,figsize=(20,6)); data={}
    for k,c in enumerate(CFG):
        g=petal(c); 
        if g.geom_type!='Polygon': print("MULTI",c['name'],[p.area for p in g.geoms]); g=max(g.geoms,key=lambda p:p.area)
        thin = g.area - g.buffer(-1.2).buffer(1.2).area
        print(c['name'], g.is_valid, len(g.interiors), round(g.area), 'thin-loss', round(thin,1), 'bounds',[round(b) for b in g.bounds])
        g=g.simplify(0.05)
        data[c['name']]=[list(map(lambda p:[round(p[0],3),round(p[1],3)],g.exterior.coords[:-1]))]+[list(map(lambda p:[round(p[0],3),round(p[1],3)],h.coords[:-1])) for h in g.interiors]
        x,y=g.exterior.xy; ax[k].fill(y,x,color='0.85'); ax[k].plot(y,x,'k',lw=.8)
        for h in g.interiors: x,y=h.xy; ax[k].fill(y,x,color='w'); ax[k].plot(y,x,'k',lw=.8)
        ax[k].set_aspect('equal'); ax[k].set_title(c['name']); ax[k].axis('off')
    plt.savefig('petals2.png',dpi=80,bbox_inches='tight')
    json.dump(data,open('petals.json','w'))
