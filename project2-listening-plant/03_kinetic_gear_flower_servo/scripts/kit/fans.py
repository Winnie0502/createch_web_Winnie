import numpy as np, math, json
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
rng=np.random.default_rng(5)
def petal(ang, L, W, bend, notch, hole, seed):
    r=np.random.default_rng(seed); n=80; u=np.linspace(0,1,n)
    a=math.radians(ang)+bend*u**1.5
    P=np.zeros((n,2)); ds=L/(n-1)
    for i in range(1,n): P[i]=P[i-1]+ds*np.array([math.cos(a[i-1]),math.sin(a[i-1])])
    P+=np.array([7*math.cos(math.radians(ang)),7*math.sin(math.radians(ang))])
    T=np.stack([np.cos(a),np.sin(a)],1); N=np.stack([-T[:,1],T[:,0]],1)
    w=W/2*(0.45+0.55*np.sin(np.clip(u/0.35,0,1)*np.pi/2))*(1-0.25*u)+0.6*np.sin(u*9+seed)*u*0.5
    left=P+N*w[:,None]; right=P-N*w[:,None]
    tip=[P[-1]+T[-1]*w[-1]*0.9]
    if notch:   # split / bitten tip
        tip=[P[-1]+T[-1]*2.5+N[-1]*w[-1]*0.7, P[-1]-T[-1]*5, P[-1]+T[-1]*2.5-N[-1]*w[-1]*0.7]
    g=Polygon(np.vstack([right,tip,left[::-1]])).buffer(0)
    if hole:
        i=int(0.55*n); c=P[i]; hw=w[i]-2.0
        if hw>1.2:
            h=LineString([P[int(0.42*n)],P[int(0.68*n)]]).buffer(hw*0.8)
            g=g.difference(h)
    return g
def fan(spec,seed):
    shapes=[Point(0,0).buffer(11,64)]
    for k,(ang,L,W,bend,notch,hole) in enumerate(spec):
        shapes.append(petal(ang,L*0.92,W,bend,notch,hole,seed*10+k))
    g=unary_union(shapes).buffer(0.8).buffer(-0.8)
    return g
SPECS=[
 [(-15,70,10,0.10,0,0),(0,78,11,-0.05,1,0),(15,66,10,-0.15,0,1)],
 [(-13,74,11,0.20,0,1),(1,64,10,0.0,0,0),(16,72,9.5,-0.25,1,0)],
 [(-16,62,10,-0.10,1,0),(0,80,11.5,0.12,0,1),(14,68,10,0.05,0,0)],
 [(-14,76,10,0.05,0,0),(2,70,10.5,-0.20,0,1),(16,60,9,-0.30,1,0)],
 [(-15,68,11,0.25,0,1),(0,74,10,0.0,1,0),(15,72,10,-0.12,0,0)],
 [(-12,64,9.5,0.15,1,0),(2,78,11,-0.10,0,0),(17,70,10.5,-0.20,0,1)],
 [(-16,72,10,0.0,0,0),(0,66,10,0.18,0,1),(14,76,11,-0.08,1,0)],
 [(-14,70,10.5,0.12,0,1),(1,72,10,-0.15,1,0),(15,64,9.5,-0.05,0,0)],
]
if __name__=="__main__":
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,8,figsize=(24,4)); data=[]
    for k,s in enumerate(SPECS):
        g=fan(s,k+1)
        if g.geom_type!='Polygon': g=max(g.geoms,key=lambda p:p.area)
        sq=Polygon([(-5.2,-5.2),(5.2,-5.2),(5.2,5.2),(-5.2,5.2)])
        g=g.difference(sq).simplify(0.06)
        b=g.bounds; thin=g.area-g.buffer(-1.0).buffer(1.0).area
        print(k,g.is_valid,len(g.interiors),[round(x) for x in b],round(b[2]-b[0]),round(b[3]-b[1]),'thin',round(thin,1))
        data.append([[[round(x,2),round(y,2)] for x,y in g.exterior.coords[:-1]]]+[[[round(x,2),round(y,2)] for x,y in h.coords[:-1]] for h in g.interiors])
        x,y=g.exterior.xy; ax[k].fill(x,y,color='0.85'); ax[k].plot(x,y,'k',lw=.6)
        for h in g.interiors: x,y=h.xy; ax[k].fill(x,y,color='w'); ax[k].plot(x,y,'k',lw=.6)
        ax[k].set_aspect('equal'); ax[k].axis('off')
    plt.savefig('fans.png',dpi=60,bbox_inches='tight'); json.dump(data,open('fans.json','w'),separators=(',',':'))
