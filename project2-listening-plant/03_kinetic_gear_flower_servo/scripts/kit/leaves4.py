import numpy as np, math, json
from shapely.geometry import Polygon, box, LineString
from shapely.ops import unary_union
def blade(P,w,spl,nsp,seed,side_bias=1.0):
    rng=np.random.default_rng(seed); n=len(P); u=np.linspace(0,1,n)
    T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.stack([-T[:,1],T[:,0]],1)
    # irregular spike positions and lengths
    marks=np.sort(rng.uniform(0.08,0.96,nsp)); lens=rng.uniform(0.6,1.4,nsp)*spl
    up=[];lo=[]
    for i in range(n):
        e=0;e2=0
        for m,l in zip(marks,lens):
            d=(u[i]-m)/0.06
            if 0<=d<1: e=max(e,l*d**2.5)
            d2=(u[i]-m-0.03)/0.05
            if 0<=d2<1 and u[i]<0.85: e2=max(e2,0.7*l*side_bias*d2**2.5)
        up.append(P[i]+N[i]*(w[i]+e)); lo.append(P[i]-N[i]*(w[i]+e2))
    return Polygon(up+[P[-1]+T[-1]*7]+lo[::-1]).buffer(0)
def curve(pts,n=140):
    c=np.array(pts,float); c=np.vstack([2*c[0]-c[1],c,2*c[-1]-c[-2]]); out=[]
    segs=len(pts)-1
    for k in range(n):
        x=k/(n-1)*segs; i=min(int(x),segs-1); t=x-i
        p0,p1,p2,p3=c[i],c[i+1],c[i+2],c[i+3]
        out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    return np.array(out)
U=np.linspace(0,1,140)
def W(m,root=2.4,p=0.8): return m*np.sin(np.pi*np.clip(U,0.03,1)**p)+root*(1-U)+0.6
def leaf(v):
    seed=v
    if v==0:
        P=curve([(0,26),(18,46),(48,50),(70,30),(82,1.5)]); parts=[blade(P,W(7.5),9,12,seed)]
        Q=curve([(26,46),(30,62),(42,72),(50,70)]); parts.append(blade(Q,W(3.2,1.5),6,5,seed+9))
    elif v==1:
        P=curve([(0,26),(16,40),(42,44),(66,28),(84,1.5)]); parts=[blade(P,W(7),8,11,seed)]
        Q=curve([(30,44),(46,58),(66,62),(80,54)]); parts.append(blade(Q,W(4,1.6),7,7,seed+5))
    elif v==2:
        P=curve([(0,28),(6,50),(22,68),(42,72),(54,62),(50,52)]); parts=[blade(P,W(8),9,13,seed)]
        Q=curve([(2,24),(30,26),(60,16),(86,1.5)]); parts.append(blade(Q,W(4.5,2.2,0.7),6,8,seed+3,0.6))
    else:
        P=curve([(0,26),(20,52),(50,56),(70,34),(84,1.5)]); parts=[blade(P,W(9),10,14,seed)]
    tab=unary_union([box(-7.5,10.5,-2.6,29.5),box(-2.6,10.5,0.5,33)])
    g=unary_union(parts+[tab]).buffer(0.5).buffer(-0.5)
    g=g.intersection(box(-10,0,200,200))
    if g.geom_type!='Polygon': g=max(g.geoms,key=lambda p:p.area)
    return Polygon(g.exterior)
if __name__=="__main__":
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,4,figsize=(16,3.5)); data=[]
    for v in range(4):
        g=leaf(v); g=g.simplify(0.12); b=g.bounds
        touch=min(y for x,y in g.exterior.coords if x>40)
        print(v,g.is_valid,len(g.interiors),[round(t) for t in b],round(b[2]-b[0]),round(b[3]-b[1]),'touch',round(touch,1),'thin',round(g.area-g.buffer(-1.0).buffer(1.0).area))
        data.append([[[round(x,1),round(y,1)] for x,y in g.exterior.coords[:-1]]]+[[[round(x,1),round(y,1)] for x,y in h.coords[:-1]] for h in g.interiors])
        X,Y=g.exterior.xy; ax[v].fill(X,Y,color='0.75'); ax[v].plot(X,Y,'k',lw=.5)
        for h in g.interiors: X,Y=h.xy; ax[v].fill(X,Y,color='w')
        ax[v].axhline(0,color='r',lw=.5); ax[v].set_aspect('equal')
    plt.savefig('leaves4.png',dpi=70,bbox_inches='tight'); json.dump(data,open('leaves4.json','w'),separators=(',',':'))
