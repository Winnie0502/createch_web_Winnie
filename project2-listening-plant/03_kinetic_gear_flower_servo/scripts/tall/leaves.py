import numpy as np, math, json
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
def leaf(L, a0, a1, wmax, nsp, sp, seed):
    rng=np.random.default_rng(seed); n=160; u=np.linspace(0,1,n)
    ang=np.radians(a0+(a1-a0)*u**1.2)
    ds=L/(n-1); P=np.zeros((n,2))
    for i in range(1,n): P[i]=P[i-1]+ds*np.array([math.cos(ang[i-1]),math.sin(ang[i-1])])
    T=np.stack([np.cos(ang),np.sin(ang)],1); N=np.stack([-T[:,1],T[:,0]],1)
    w=wmax*np.sin(np.pi*np.clip(u,0,1)**0.8)**0.9+0.6
    w[:8]=np.maximum(w[:8],6.3)
    def side(sgn):
        pts=[]
        for i in range(n):
            e=0
            ph=(u[i]*nsp+(0.5 if sgn<0 else 0))%1
            if 0.12<u[i]<0.95: e=sp*(ph**3)*(1+0.3*rng.standard_normal()*0)   # holly spikes
            pts.append(P[i]+N[i]*sgn*(w[i]+e))
        return pts
    out=side(1)+[P[-1]+T[-1]*5]+side(-1)[::-1]
    g=Polygon(out).buffer(0)
    g=unary_union([g,box(-6.5,-6,6.5,1.5)]).buffer(0.4).buffer(-0.4)
    return g
CFG=[(78,80,38,13,6,5.5,1),(70,72,25,12,5,5,2),(66,88,55,10,5,4.5,3),(74,76,20,14,7,6,4),(60,84,40,11,4,5,5)]
if __name__=="__main__":
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,5,figsize=(16,4)); data=[]
    for k,c in enumerate(CFG):
        g=leaf(*c).simplify(0.08)
        print(k,g.is_valid,g.geom_type,[round(b) for b in g.bounds], round(g.area-g.buffer(-1.1).buffer(1.1).area,1))
        data.append([[round(x,1),round(y,1)] for x,y in g.exterior.coords[:-1]])
        x,y=g.exterior.xy; ax[k].fill(x,y,color='0.8'); ax[k].plot(x,y,'k',lw=.7); ax[k].set_aspect('equal'); ax[k].axis('off')
    plt.savefig('leaves.png',dpi=70,bbox_inches='tight'); json.dump(data,open('leaves.json','w'),separators=(',',':'))
