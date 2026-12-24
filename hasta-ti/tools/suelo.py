# Limpia la ortofoto PNOA: quita coches y copas de la calzada, iguala sombras y separa la pintura vial.
import cv2,numpy as np,pickle,os,sys,glob,math
from shapely.geometry import box
R='/home/claude/ref/';OUT='/home/claude/hasta-ti/data/s/';os.makedirs(OUT,exist_ok=True)
G=pickle.load(open(R+'geo.pkl','rb'));Z=np.load(R+'lidar.npz');veg,edi=Z['v'],Z['e']
KX=111320*math.cos(math.radians(37.3826));KZ=110990;PX=200/1024
def raster(g,x0,z0,n):
    M=np.zeros((n,n),np.uint8)
    if g is None or g.is_empty: return M
    f=lambda c:np.round((np.array(c)[:,:2]-[x0,z0])/PX*8).astype(np.int32)
    for p in getattr(g,'geoms',[g]):
        if p.geom_type=='Polygon': cv2.fillPoly(M,[f(p.exterior.coords)]+[f(r.coords) for r in p.interiors],255,shift=3)
    return M
def lid(a,x0,z0,n):
    x=x0+(np.arange(n)+.5)*PX;z=z0+(np.arange(n)+.5)*PX;u=((x/KX-5.95)+5.981655)/.0000305845410628-.5;v=(37.406927-(37.3826-z/KZ))/.0000237626373626-.5
    U,V=np.meshgrid(u.astype(np.float32),v.astype(np.float32));return cv2.remap(a.astype(np.float32),U,V,cv2.INTER_LINEAR)
def mosaico(tx,tz,p):
    n=1024;M=np.zeros((n+2*p,n+2*p,3),np.uint8)
    for a in(-1,0,1):
        for b in(-1,0,1):
            im=cv2.imread(f'{R}orto/{tx+a}_{tz+b}.jpg')
            if im is None: im=np.full((n,n,3),110,np.uint8)
            y=p+b*n;x=p+a*n;ya,yb=max(0,y),min(n+2*p,y+n);xa,xb=max(0,x),min(n+2*p,x+n);M[ya:yb,xa:xb]=im[ya-y:yb-y,xa-x:xb-x]
    return M
import json
from shapely.strtree import STRtree
from shapely.geometry import Point
CO=[c for c in json.load(open(R+'real.json'))['c']];CT=STRtree([Point(c[0],c[1]) for c in CO])
PASOS=np.array([[p[2]/10,p[3]/10] for p in json.load(open('/home/claude/hasta-ti/data/osm.json'))['p'] if p[0]=='crossing'])
def coches(bx,x0,z0,n):
    M=np.zeros((n,n),np.uint8)
    for i in CT.query(bx.buffer(4)):
        x,z,a=CO[i][:3];s_,c_=math.sin(a),math.cos(a);P=[((x+s_*u*2.6+c_*v*1.2-x0)/PX,(z+c_*u*2.6-s_*v*1.2-z0)/PX) for u,v in((1,1),(1,-1),(-1,-1),(-1,1))];cv2.fillPoly(M,[np.round(np.array(P)*8).astype(np.int32)],255,shift=3)
    return M>0
OBRA=pickle.load(open(R+'obra.pkl','rb'))
def nblur(im,m,s):
    k=4;h,w=m.shape;a=cv2.resize(im*m[...,None],(w//k,h//k),interpolation=cv2.INTER_AREA);b=cv2.resize(m,(w//k,h//k),interpolation=cv2.INTER_AREA)
    a=cv2.GaussianBlur(a,(0,0),s/k);b=cv2.GaussianBlur(b,(0,0),s/k);return cv2.resize(a/(b[...,None]+1e-4),(w,h)),cv2.resize(b,(w,h))
def trazos(mk):
    # la pintura se alisa a lo largo de su propia dirección: bordes rectos y huecos de las discontinuas intactos
    g=cv2.GaussianBlur(mk,(0,0),1.0);gx=cv2.Sobel(g,cv2.CV_32F,1,0);gy=cv2.Sobel(g,cv2.CV_32F,0,1);s=4.5
    a,b,c=[cv2.GaussianBlur(q,(0,0),s) for q in(gx*gx,gy*gy,gx*gy)];th=.5*np.arctan2(2*c,a-b)+np.pi/2;co=np.sqrt((a-b)**2+4*c*c)/(a+b+1e-5);co=((co-.45)/.35).clip(0,1);dx,dy=np.cos(th).astype(np.float32),np.sin(th).astype(np.float32)
    n=mk.shape[0];Y,X=np.mgrid[0:n,0:n].astype(np.float32);R=np.zeros_like(mk);W=0
    for k in range(-13,14):
        w=math.exp(-(k/8)**2);R+=w*cv2.remap(mk,X+dx*k,Y+dy*k,cv2.INTER_LINEAR);W+=w
    f=R/W*co+cv2.GaussianBlur(mk,(0,0),.9)*(1-co);m=cv2.dilate(f,np.ones((5,5)));v=f/np.maximum(m,.2);return v*((m-.1)/.11).clip(0,1)
def hacer(tx,tz,decks=None):
    p=128;n=1024+2*p;x0=tx*200-p*PX;z0=tz*200-p*PX;bx=box(x0,z0,x0+n*PX,z0+n*PX);im=mosaico(tx,tz,p).astype(np.float32)
    A=raster(G['A'].intersection(bx),x0,z0,n)>0;B=raster(G['Bu'].intersection(bx),x0,z0,n)>0;V=lid(veg,x0,z0,n);D=raster(decks.intersection(bx),x0,z0,n)>0 if decks is not None else np.zeros_like(A)
    L=im@np.array([.114,.587,.299],np.float32);g_,r_,b_=im[...,1],im[...,2],im[...,0];verde=(g_>r_*1.03)&(g_>b_*1.02);arb=((V>2.0)&(verde|(L<62)))|((V>3.2)&(L<75));arb=cv2.dilate(cv2.morphologyEx(arb.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5))),np.ones((9,9)))>0
    # --- calzada ---
    sat=im.max(2)-im.min(2);ok=(A&~arb&~D&(sat<30)).astype(np.float32);loc,_=nblur(im,ok,14);Ll=loc@np.array([.114,.587,.299],np.float32)
    rob=ok*(np.abs(L-Ll)<16);loc,w=nblur(im,rob.astype(np.float32),11);Ll=loc@np.array([.114,.587,.299],np.float32)
    lit=rob*(Ll>np.percentile(Ll[A&(rob>0)],35) if (A&(rob>0)).any() else 0);tgt,wt=nblur(im,lit.astype(np.float32),90);Lt=tgt@np.array([.114,.587,.299],np.float32);tm=np.array([98,100,102],np.float32);tgt=np.where((wt>.004)[...,None],tgt*.55+tm*.45*(Lt[...,None]/100).clip(.8,1.15),tm)
    res=np.abs(im-loc).max(2)/np.maximum(Ll,28)*70;bl=((res>24)&A).astype(np.uint8);car=cv2.morphologyEx(bl,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)));car=cv2.dilate(car,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))>0
    gain=(tgt.mean(2)/np.maximum(Ll,20)).clip(.7,3.2);out=im.copy();cal=(im-loc)*np.minimum(gain,2.3)[...,None]*.8+tgt
    rng=np.random.default_rng(1);ns=cv2.GaussianBlur(rng.normal(0,1,(n,n)).astype(np.float32),(0,0),1.2)*7;CC=coches(bx,x0,z0,n);OB=raster(OBRA.intersection(bx),x0,z0,n)>0;malo=car|arb|D|(w<.02)|CC|OB;mf=cv2.GaussianBlur(malo.astype(np.float32),(0,0),1.6)[...,None];cal=cal*(1-mf)+(tgt+ns[...,None])*mf
    Lc=cal@np.array([.114,.587,.299],np.float32);sc=cal.max(2)-cal.min(2);mk=((Lc-tgt.mean(2)-8)/36).clip(0,1);am=(cal[...,2]-cal[...,0]>38)&(Lc>tgt.mean(2)+8);mk=mk*((sc<60)|am)*(1-mf[...,0]);mk[~A]=0;pm=cv2.GaussianBlur(cv2.dilate((mk>.22).astype(np.uint8),np.ones((5,5))).astype(np.float32),(0,0),1)[...,None];cal=cal*(1-pm)+(tgt+ns[...,None])*pm;mk=trazos(mk.astype(np.float32))*A
    dt=cv2.distanceTransform(A.astype(np.uint8),cv2.DIST_L2,5)*PX;anch=cv2.dilate(dt,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41)));zp=np.zeros((n,n),np.uint8)
    for q in PASOS[(np.abs(PASOS-[x0+n*PX/2,z0+n*PX/2]).max(1)<130)]: cv2.circle(zp,(int((q[0]-x0)/PX),int((q[1]-z0)/PX)),int(5.5/PX),1,-1)
    lin=np.zeros((n,n),np.uint8);bor=np.zeros((n,n),np.uint8);nc,lb,st,_=cv2.connectedComponentsWithStats((mk>.35).astype(np.uint8))
    for i in range(1,nc):
        x_,y_,w_,h_,ar=st[i]
        if ar<12: continue
        aa_=ar*PX*PX
        c_=lb[y_:y_+h_,x_:x_+w_]==i;q=cv2.minAreaRect(np.argwhere(c_)[:,::-1].astype(np.float32));lg,an=max(q[1])*PX,max(min(q[1]),1)*PX
        if lg<4.2 and lg/an<2.6 and aa_>.35 and (zp[y_:y_+h_,x_:x_+w_][c_]>0).mean()<.5: bor[y_:y_+h_,x_:x_+w_][c_]=1
        if lg>7 and an<1.1: lin[y_:y_+h_,x_:x_+w_][c_]=1
    cerca=cv2.dilate(CC.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))>0;est=((anch<4.7)&(dt<2.4))|(cerca&(dt<6)&(anch<9));mk=np.where((est&(zp==0)&(cv2.dilate(lin,np.ones((3,3)))==0))|(cv2.dilate(bor,np.ones((5,5)))>0),0,mk);gr_=cal.mean(2);cal=cal*.3+gr_[...,None]*np.array([.985,1,1.012],np.float32)*.7
    # --- resto: aclara sombras y borra copas ---
    fue=(~arb&~B&~A&(L>58)).astype(np.float32);fon,wf=nblur(im,fue,22);sg=(np.maximum(1,(82/np.maximum(L,14)))**.62)[...,None].clip(1,2.1);res2=np.minimum(im*sg,250);ma=cv2.GaussianBlur((arb&~B).astype(np.float32),(0,0),2.2)[...,None]*.88*(wf>.01)[...,None];res2=res2*(1-ma)+(fon*.86+ns[...,None])*ma
    aa=cv2.GaussianBlur(A.astype(np.float32),(0,0),.8)[...,None];out=res2*(1-aa)+cal*aa
    out[B]=np.minimum(im*np.sqrt(sg),250)[B];s=slice(p,p+1024);return out[s,s].clip(0,255).astype(np.uint8),(mk[s,s]*255).astype(np.uint8)
if __name__=='__main__':
    dk=pickle.load(open(R+'decks.pkl','rb')) if os.path.exists(R+'decks.pkl') else None
    T=[tuple(map(int,a.split(','))) for a in sys.argv[1:] if ',' in a] or [tuple(map(int,os.path.basename(f)[:-4].split('_'))) for f in glob.glob(R+'orto/*.jpg')]
    for t in T:
        a,m=hacer(*t,dk);k=f'{t[0]}_{t[1]}';cv2.imwrite(OUT+k+'.webp',a,[cv2.IMWRITE_WEBP_QUALITY,70]);cv2.imwrite(OUT+k+'m.webp',m,[cv2.IMWRITE_WEBP_QUALITY,74])
    print(len(T))
