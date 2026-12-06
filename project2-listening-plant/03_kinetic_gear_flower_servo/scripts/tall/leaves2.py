import numpy as np, math, json
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
def leaf(L, a0, a1, wmax, nsp, sp, wav):
    n=200; u=np.linspace(0,1,n)
    ang=np.radians(a0+(a1-a0)*u**1.15)
    ds=L/(n-1); P=np.zeros((n,2))
    for i in range(1,n): P[i]=P[i-1]+ds*np.array([math.cos(ang[i-1]),math.sin(ang[i-1])])
    T=np.stack([np.cos(ang),np.sin(ang)],1); N=np.stack([-T[:,1],T[:,0]],1)
    w=wmax*np.sin(np.pi*np.clip(u,0,1)**0.7)**1.1+0.5
    w[:10]=np.maximum(w[:10],5.6)
    def side(sgn):
        out=[]
        for i in range(n):
            e=0
            if 0.1<u[i]<0.97:
                ph=(u[i]*nsp+(0.5 if sgn<0 else 0))%1
                e=sp*(ph**4)*(0.6+0.4*u[i]) + wav*math.sin(u[i]*math.pi*nsp*0.5+sgn)*w[i]/wmax
            out.append(P[i]+N[i]*sgn*max(w[i]+e,0.6))
        return out
    g=Polygon(side(1)+[P[-1]+T[-1]*8]+side(-1)[::-1]).buffer(0)
    g=unary_union([g,box(-6,-6,6,2.0)]).buffer(0.5).buffer(-0.5)
    return g
# (L, start angle, end angle, half width, spikes, spike len, wave)
CFG=[(110,82,-35,14,9,6.5,1.2),   # big arching, tip droops below the lid
     (110,78,-20,12,8,6.0,1.5),
     (100,86,10,11,7,5.5,1.0),    # taller, half arched
     (92,88,40,10,6,5.0,0.8),     # upright inner leaf
     (112,75,-45,13,10,6.0,1.4),
     (104,84,-5,15,7,7.0,1.8)]
if __name__=="__main__":
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,6,figsize=(20,4)); data=[]
    for k,c in enumerate(CFG):
        g=leaf(*c)
        if g.geom_type!='Polygon': g=max(g.geoms,key=lambda p:p.area)
        g=g.simplify(0.08); b=g.bounds
        print(k,g.is_valid,[round(x) for x in b],'size',round(b[2]-b[0]),round(b[3]-b[1]))
        data.append([[round(x,1),round(y,1)] for x,y in g.exterior.coords[:-1]])
        x,y=g.exterior.xy; ax[k].fill(x,y,color='0.75'); ax[k].plot(x,y,'k',lw=.6); ax[k].set_aspect('equal'); ax[k].axis('off')
    plt.savefig('leaves2.png',dpi=70,bbox_inches='tight'); json.dump(data,open('leaves2.json','w'),separators=(',',':'))
