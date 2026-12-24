# Árboles (LiDAR + ortofoto + especies de OSM) y coches aparcados (ortofoto) en su posición real.
import sys;sys.path.insert(0,'/home/claude/hasta-ti/tools')
from suelo import *
import json,random
random.seed(3)
ex=json.load(open(R+'extra.json'));osm=json.load(open('/home/claude/hasta-ti/data/osm.json'));mundo=json.load(open('/home/claude/hasta-ti/data/mundo.json'))
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree
rl=[LineString([(p[0]/10,p[1]/10) for p in r['p']]) for r in mundo['routes']]
E0=[(x/10,z/10,k[3:]) for k,n,x,z in ex['P'] if k.startswith('tr=')]+[(x/10,z/10,sp or 'x') for k,sp,x,z,_ in osm['p'] if k=='tree'];et=STRtree([Point(e[0],e[1]) for e in E0]) 
def esp(x,z):
    i=et.query(Point(x,z).buffer(2.8));b=None
    for j in i:
        d=math.hypot(E0[j][0]-x,E0[j][1]-z)
        if E0[j][2]!='x' and (b is None or d<b[0]): b=(d,E0[j][2].lower())
    return b[1] if b else ''
def clase(s,h,r,L,gris):
    if 'citrus' in s: return 0
    if any(q in s for q in('phoenix','palm','washing')): return 1
    if any(q in s for q in('platanus','celtis','brachy','quercus','bauhinia')): return 2
    if 'pinus' in s or 'needle' in s: return 5 if r>h*.24 else 6
    if 'eucalyptus' in s: return 8
    if 'schinus' in s: return 9
    if 'olea' in s: return 0
    if 'ficus' in s: return 7
    if 'jacaranda' in s: return 3
    if h<2.6: return 4
    if h<5.4 and r<2.6: return 0
    if h>6.5 and r<h*.2: return 1 if L>60 else 6
    if L<52 and h>7: return 7
    return 2 if h>8.5 else 3 if L>72 else 2
arb_=[];car_=[];PM=dict(cv2=1)
def lejos(x,z,d): return min(l.distance(Point(x,z)) for l in rl)>d
TT=[tuple(map(int,os.path.basename(f)[:-4].split('_'))) for f in glob.glob(R+'orto/*.jpg')]
for tx,tz in TT:
    p=64;n=1024+2*p;x0=tx*200-p*PX;z0=tz*200-p*PX;bx=box(x0,z0,x0+n*PX,z0+n*PX)
    if min(l.distance(box(tx*200,tz*200,tx*200+200,tz*200+200)) for l in rl)>80: continue
    im=mosaico(tx,tz,p).astype(np.float32);A=raster(G['A'].intersection(bx),x0,z0,n)>0;B=raster(G['Bu'].intersection(bx),x0,z0,n)>0;V=lid(veg,x0,z0,n);Ed=lid(edi,x0,z0,n)
    L=im@np.array([.114,.587,.299],np.float32);g_,r_,b_=im[...,1],im[...,2],im[...,0];ver=(g_>r_*.985)&(g_>b_*1.045)
    Vd=cv2.dilate(V,np.ones((9,9)));C=(((Vd>1.6)&ver)|((V>2.6)&(L<84)&(g_>b_*.93)))&~B;C=C.astype(np.uint8);el=lambda k:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k));C=cv2.morphologyEx(cv2.morphologyEx(cv2.medianBlur(C,7),cv2.MORPH_CLOSE,el(11)),cv2.MORPH_OPEN,el(9))
    dt=cv2.GaussianBlur(cv2.distanceTransform(C,cv2.DIST_L2,5)*PX,(0,0),4.2);mx=cv2.dilate(dt,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(23,23)));ys,xs=np.where((dt>=mx-1e-4)&(dt>.75));o=np.argsort(-dt[ys,xs]);ac=[];cub=np.zeros((n,n),np.uint8)
    def pon(y,x,r):
        for a,b,c in ac:
            if math.hypot(a-x,b-y)*PX<.8*max(r,c)+.3*min(r,c): return
        ac.append((x,y,r));cv2.circle(cub,(int(x),int(y)),int(r/PX),1,-1)
    for i in o:
        r=float(dt[ys[i],xs[i]])+.45
        pon(ys[i],xs[i],min(r,5.2))
    # interior de masas: rellena lo que quede sin cubrir
    falta=(C>0)&(cub==0);dy,dx=np.where(falta);idx=np.random.default_rng(5).permutation(len(dy))[:1500]
    for i in idx:
        if not cub[dy[i],dx[i]]:
            h=V[dy[i],dx[i]]
            if h>3.2 and dt[dy[i],dx[i]]>.9: pon(dy[i],dx[i],float(np.clip(h*.34,2.2,3.7)))
    for x,y,r in ac:
        X=x0+(x+.5)*PX;Z_=z0+(y+.5)*PX
        if not(tx*200<=X<tx*200+200 and tz*200<=Z_<tz*200+200) or lejos(X,Z_,78): continue
        k=max(2,int(r*.7/PX));sl=(slice(max(0,int(y)-k),int(y)+k),slice(max(0,int(x)-k),int(x)+k));h=float(V[sl].max())
        if h<1.5: continue
        m=C[sl]>0;c=im[sl][m].mean(0) if m.any() else np.array([50,75,60.]);s=esp(X,Z_);t=clase(s,h,r,float(L[sl].mean()),0);arb_.append([round(X,1),round(Z_,1),t,round(h,1),round(r,1),[int(v) for v in c[::-1]],1 if s else 0])
    # coches aparcados
    cerca=cv2.dilate(A.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(75,75)))>0;zo=cerca&~B&(cv2.dilate(C,np.ones((9,9)))==0)&(Ed<1.6)&(cv2.GaussianBlur(V,(0,0),4)<1.7);adent=cv2.distanceTransform(A.astype(np.uint8),cv2.DIST_L2,5)*PX
    lab=cv2.cvtColor((im/255).astype(np.float32),cv2.COLOR_BGR2LAB);med=cv2.medianBlur(cv2.resize(im,(n//4,n//4),interpolation=cv2.INTER_AREA).astype(np.uint8),21);ml_=cv2.resize(med,(n,n)).astype(np.float32);ml=cv2.cvtColor((ml_/255).astype(np.float32),cv2.COLOR_BGR2LAB);dE=np.sqrt(((lab-ml)**2*np.array([1,1.6,1.6],np.float32)).sum(2))
    D=np.minimum(dE,30)*zo+0.;D[~zo]=6;D=D.astype(np.float32);k=33;yy,xx=np.mgrid[-k:k+1,-k:k+1]*PX;best=np.full((n,n),-99,np.float32);bang=np.zeros((n,n),np.float32)
    for an in range(0,180,9):
        t=math.radians(an);u=xx*math.cos(t)+yy*math.sin(t);v=-xx*math.sin(t)+yy*math.cos(t);dn=(abs(u)<2.05)&(abs(v)<.85);la=(abs(u)<2.05)&(abs(v)>1.08)&(abs(v)<1.4);pu=(abs(v)<.8)&(abs(u)>2.45)&(abs(u)<2.95);K=dn/dn.sum()-.62*la/la.sum()-.38*pu/pu.sum()
        r_=cv2.filter2D(D,-1,K.astype(np.float32),borderType=cv2.BORDER_REPLICATE);m=r_>best;best[m]=r_[m];bang[m]=an
    best[~zo]=-9;mx=cv2.dilate(best,el(7));yy,xx=np.where((best>=mx)&(best>8.2));o=np.argsort(-best[yy,xx]);ok_=[]
    for i in o:
        x,y,an=int(xx[i]),int(yy[i]),math.radians(bang[yy[i],xx[i]]);bad=False
        for a,b,c in ok_:
            dx,dy=(x-a)*PX,(y-b)*PX
            if abs(dx)>5 or abs(dy)>5: continue
            for q in(c,an):
                if abs(dx*math.cos(q)+dy*math.sin(q))<3.9 and abs(-dx*math.sin(q)+dy*math.cos(q))<1.75: bad=True
            if bad: break
        if bad: continue
        lad=[]
        for sg in(-1,1):
            px_=int(x-math.sin(an)*sg*1.45/PX);py_=int(y+math.cos(an)*sg*1.45/PX)
            if 3<px_<n-4 and 3<py_<n-4: lad.append(im[py_-2:py_+3,px_-2:px_+3].reshape(-1,3).mean(0))
        if len(lad)<2 or np.abs(lad[0]-lad[1]).max()>30: continue
        ok_.append((x,y,an))
        if adent[y,x]>3.8: continue
        X=x0+(x+.5)*PX;Z_=z0+(y+.5)*PX
        if not(tx*200<=X<tx*200+200 and tz*200<=Z_<tz*200+200) or lejos(X,Z_,72): continue
        c=im[max(0,y-5):y+6,max(0,x-5):x+6].reshape(-1,3);c=c[np.abs(c-ml_[y,x]).max(1).argsort()[-60:]].mean(0);car_.append([round(X,1),round(Z_,1),round(math.atan2(math.cos(an),math.sin(an)),2),[int(v) for v in c[::-1]]])
# OSM: árboles censados que el LiDAR no vio (nuevos o podados)
pt=STRtree([Point(a[0],a[1]) for a in arb_]);ex2=0
for x,z,s in E0:
    if lejos(x,z,70): continue
    if len(pt.query(Point(x,z).buffer(2.6),predicate='intersects')): continue
    s=s.lower();t=clase(s,4 if 'citrus' in s else 6,2,60,0);h={0:3.8,1:9,2:6.5,3:6,5:7,6:8,8:9,9:6,7:6,4:2}[t];arb_.append([x,z,t,h,h*.36 if t!=1 else 2.4,[70,92,58],1]);ex2+=1
json.dump(dict(a=arb_,c=car_),open(R+'real.json','w'));import collections;print(len(arb_),collections.Counter(a[2] for a in arb_),'osm sin lidar',ex2,'con especie',sum(a[6] for a in arb_),'coches',len(car_))
