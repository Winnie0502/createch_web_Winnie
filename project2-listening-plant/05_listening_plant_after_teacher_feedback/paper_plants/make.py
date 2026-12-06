import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib import font_manager as fm
from scipy.interpolate import splprep, splev
fp=fm.FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
A3=(297,420); A4=(210,297)
def page(pdf,size,draw,title):
    w,h=size
    f=plt.figure(figsize=(w/25.4,h/25.4)); ax=f.add_axes([0,0,1,1]); ax.set_xlim(0,w); ax.set_ylim(0,h); ax.set_aspect('equal'); ax.axis('off')
    ax.text(12,h-14,title,fontproperties=fp,fontsize=13,va='top')
    ax.text(12,h-24,"实线 = 剪开   虚线 = 用刀背轻压折痕（叶脉）   点划线 = 粘贴位置",fontproperties=fp,fontsize=8,va='top',color='#555')
    # 50 mm scale check
    ax.plot([12,62],[10,10],'k',lw=1); ax.text(12,13,"打印后量一下：这条线应为 5 cm（打印选 100% / 实际大小）",fontproperties=fp,fontsize=7)
    draw(ax,w,h); pdf.savefig(f); plt.close(f)
def smooth(pts,n=400,closed=True):
    p=np.array(pts+[pts[0]] if closed else pts,float).T
    tck,_=splprep(p,s=0,per=closed,k=min(3,p.shape[1]-1)); return np.array(splev(np.linspace(0,1,n),tck))
# ---------- caladium ----------
def caladium(scale):
    # sagittate leaf, attach point at origin, tip downwards, lobes upwards (mm, size ~ 170 x 330 at scale 1)
    half=[(0,-215),(28,-170),(62,-100),(82,-30),(85,25),(78,70),(70,115),(62,128),(48,110),(30,72),(12,40)]
    pts=half+[(0,30)]+[(-x,y) for x,y in reversed(half[1:])]
    pts=[(x*scale,y*scale) for x,y in pts]
    return smooth(pts,600)
def draw_cal(scale,label):
    def d(ax,w,h):
        cx,cy=w/2,h*0.62
        o=caladium(scale); ax.plot(o[0]+cx,o[1]+cy,'k',lw=1.2)
        s=scale
        veins=[[(0,0),(4,-70),(2,-140),(0,-205)],[(0,0),(22,40),(42,85),(58,118)],[(0,0),(-22,40),(-42,85),(-58,118)]]
        for sgn in (1,-1):
            for y0,(ex,ey) in [(-30,(58,-55)),(-70,(66,-105)),(-110,(52,-150)),(-150,(30,-185)),(10,(70,10))]:
                veins.append([(0,y0),(sgn*ex*0.45,(y0+ey)/2+6),(sgn*ex,ey)])
        for v in veins:
            v=smooth([(x*s,y*s) for x,y in v],80,closed=False); ax.plot(v[0]+cx,v[1]+cy,'--',color='#2e7d32',lw=0.8)
        ax.plot(cx,cy,'o',ms=4,mfc='none',mec='r'); ax.text(cx+4,cy+2,"叶柄铁丝粘在背面，沿主叶脉往下贴",fontproperties=fp,fontsize=7,color='r')
        ax.text(12,h-34,label,fontproperties=fp,fontsize=9,va='top')
    return d
# ---------- rafflesia petal ----------
def draw_petals(ax,w,h):
    for k,(cx,cy) in enumerate([(w/2,h*0.42)]):
        pts=[(-35,-60),(-58,-25),(-75,20),(-80,60),(-62,100),(-30,118),(0,122),(30,118),(62,100),(80,60),(75,20),(58,-25),(35,-60)]
        o=smooth(pts,400,closed=False)
        ax.plot(o[0]+cx,o[1]+cy,'k',lw=1.2)
        ax.plot([cx-35,cx-35,cx+35,cx+35],[cy-60,cy-82,cy-82,cy-60],'k',lw=1.2)   # glue tab outline
        ax.plot([cx-35,cx+35],[cy-60,cy-60],'-.',color='#c62828',lw=0.8)
        ax.text(cx,cy-74,"粘贴片（折到下面，粘在底座圆盘上）",fontproperties=fp,fontsize=6.5,ha='center',color='#c62828')
        for a in (-0.5,0,0.5):
            v=smooth([(0,-55),(a*30,20),(a*55,80)],50,closed=False); ax.plot(v[0]+cx,v[1]+cy,'--',color='#8d6e63',lw=0.7)
        ax.text(cx,cy+40,"花瓣：这一页打印 5 次，剪 5 片",fontproperties=fp,fontsize=7,ha='center',color='#555')
def draw_core(ax,w,h):
    # tube strip: diameter 120 -> circumference 377 + 15 overlap, height 60, with tabs bottom
    x0,y0=(w-392)/2,h*0.62
    ax.plot([x0,x0+392,x0+392,x0,x0],[y0,y0,y0+60,y0+60,y0],'k',lw=1.2)
    ax.plot([x0+377]*2,[y0,y0+60],'-.',color='#c62828',lw=0.8); ax.text(x0+380,y0+30,"重叠\n粘贴",fontproperties=fp,fontsize=6,color='#c62828')
    for i in range(0,377,25):
        ax.plot([x0+i,x0+i+4,x0+i+21,x0+i+25],[y0,y0-12,y0-12,y0],'k',lw=0.8)
    ax.plot([x0,x0+377],[y0,y0],'-.',color='#c62828',lw=0.6)
    ax.text(x0,y0+66,"① 中心花筒：剪下长条，卷成直径 12 cm 的圆筒；下面的小齿往外折，粘在底座圆盘上",fontproperties=fp,fontsize=8)
    # top ring (diaphragm) with hole
    cx,cy=w*0.3,h*0.27
    t=np.linspace(0,2*np.pi,300)
    ax.plot(cx+72*np.cos(t),cy+72*np.sin(t),'k',lw=1.2); ax.plot(cx+60*np.cos(t),cy+60*np.sin(t),'-.',color='#c62828',lw=0.6)
    ax.plot(cx+32*np.cos(t),cy+32*np.sin(t),'k',lw=1.2)
    for a in np.linspace(0,2*np.pi,16,endpoint=False):
        ax.plot([cx+60*np.cos(a),cx+72*np.cos(a)],[cy+60*np.sin(a),cy+72*np.sin(a)],'k',lw=0.6)
    ax.text(cx-70,cy+82,"② 顶部圆环（中间的洞 = 植物的\"耳朵\"）\n外圈剪出小齿，往下折，粘在花筒上沿",fontproperties=fp,fontsize=7.5)
    # base disc
    cx,cy=w*0.72,h*0.27
    ax.plot(cx+80*np.cos(t),cy+80*np.sin(t),'k',lw=1.2); ax.plot(cx+60*np.cos(t),cy+60*np.sin(t),'-.',color='#c62828',lw=0.6)
    ax.text(cx-75,cy+90,"③ 底座圆盘（直径 16 cm，可用厚卡纸）\n花筒粘在虚线圈上，5 片花瓣的粘贴片粘在外圈",fontproperties=fp,fontsize=7.5)
with PdfPages("paper_plant_templates.pdf") as pdf:
    page(pdf,A3,draw_cal(1.0,"彩叶芋大叶子 — 长约 34 cm（建议做 2 片）"),"Caladium 彩叶芋叶子模板 · 大号 · A3")
    page(pdf,A3,draw_cal(0.8,"彩叶芋中叶子 — 长约 27 cm（建议做 2–3 片，可再缩小打印做小叶子）"),"Caladium 彩叶芋叶子模板 · 中号 · A3")
    page(pdf,A4,draw_petals,"Rafflesia 大王花花瓣模板 · A4")
    page(pdf,(420,297),draw_core,"Rafflesia 大王花花心模板 · A3 横向")
# preview
import subprocess
subprocess.run(["pdftoppm","-png","-r","25","paper_plant_templates.pdf","prev"])
