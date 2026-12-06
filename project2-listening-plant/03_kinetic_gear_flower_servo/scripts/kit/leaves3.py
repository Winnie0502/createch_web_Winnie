import numpy as np, math, json
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
def leaf(L,peak,wid,nsp,spl,seed):
    n=160; u=np.linspace(0,1,n)
    # midrib: leaves the cup at y=24, arches up to 'peak', comes down to the table at y=5
    x=L*u; y=24+(peak-24)*np.sin(np.pi*np.clip(u/0.55,0,1)*0.5)*(1-u**2.2)-26*u**2.2
    P=np.stack([x,y],1); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.stack([-T[:,1],T[:,0]],1)
    w=wid*np.sin(np.pi*np.clip(u,0.02,1)**0.8)**0.8+3.5*(1-u)
    up=[];lo=[]
    for i in range(n):
        ph=(u[i]*nsp)%1; e=spl*(ph**3) if 0.08<u[i]<0.96 else 0
        ph2=(u[i]*nsp+0.5)%1; e2=0.6*spl*(ph2**3) if 0.15<u[i]<0.8 else 0
        up.append(P[i]+N[i]*(w[i]+e)); lo.append(P[i]-N[i]*(w[i]+e2))
    g=Polygon(up+[P[-1]+T[-1]*6]+lo[::-1]).buffer(0)
    foot=box(L-22,0,L-2,6)                      # flat foot that sits on the table
    tab=unary_union([box(-7.5,10.5,-2.6,29.5),box(-2.6,10.5,0.5,33)])
    g=unary_union([g,tab]).buffer(0.5).buffer(-0.5)
    from shapely.geometry import box as bx
    g=g.intersection(bx(-10,0,200,200))          # nothing below the table
    return g
CFG=[(86,46,11,9,6.0,1),(82,40,12,8,6.5,2)]
if __name__=="__main__":
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,2,figsize=(10,3)); data=[]
    for k,c in enumerate(CFG):
        g=leaf(*c)
        if g.geom_type!='Polygon': g=max(g.geoms,key=lambda p:p.area)
        g=g.simplify(0.1); b=g.bounds
        print(k,g.is_valid,[round(v) for v in b],round(b[2]-b[0]),round(b[3]-b[1]),len(g.interiors))
        data.append([[round(x,1),round(y,1)] for x,y in g.exterior.coords[:-1]])
        X,Y=g.exterior.xy; ax[k].fill(X,Y,color='0.8'); ax[k].plot(X,Y,'k',lw=.6); ax[k].axhline(0,color='r',lw=.5); ax[k].set_aspect('equal')
    plt.savefig('leaves3.png',dpi=70,bbox_inches='tight'); json.dump(data,open('leaves3.json','w'),separators=(',',':'))
