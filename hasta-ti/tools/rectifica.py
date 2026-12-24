import json,cv2,numpy as np,os,math
R='/home/claude/ref/';o=json.load(open(R+'orden.json'));OUT='/home/claude/hasta-ti/data/f/';os.makedirs(OUT,exist_ok=True)
def zhang(q,w,h,f):
    c=np.array([w/2,h/2]);m=[np.array([*(p-c),1.]) for p in q] # tl tr br bl
    m1,m2,m4,m3=m[0],m[1],m[2],m[3];k2=np.dot(np.cross(m1,m4),m3)/np.dot(np.cross(m2,m4),m3);k3=np.dot(np.cross(m1,m4),m2)/np.dot(np.cross(m3,m4),m2);n2=k2*m2-m1;n3=k3*m3-m1
    try: fe=math.sqrt(max(0,-(n2[0]*n3[0]+n2[1]*n3[1])/(n2[2]*n3[2])))
    except Exception: fe=0
    d=np.array([1/f,1/f,1]);v=np.linalg.norm(n2*d)/np.linalg.norm(n3*d);return (v if np.isfinite(v) else (math.dist(q[0],q[1])+math.dist(q[3],q[2]))/(math.dist(q[0],q[3])+math.dist(q[1],q[2]))),fe
L=[l.split() for l in open('/home/claude/hasta-ti/tools/fachadas.txt') if l.strip()];F=[];Q={}
for l in L:
    if ',' in l[1]:
        im=cv2.imread(R+f'fach/{o[int(l[0])][0]}.webp');h,w=im.shape[:2];q=np.array([[float(v) for v in p.split(',')] for p in l[1:5]])*[w/330,h/248];Q[l[0]]=(im,q,int(l[5]));F.append(zhang(q,w,h,400)[1])
F=[f for f in F if 150<f<1200];f=float(np.median(F));print('f',f,len(F))
idx={}
from scipy.optimize import minimize
from concurrent.futures import ProcessPoolExecutor
def afina(im,q):
    h,w=im.shape[:2];k=360/w;g=cv2.GaussianBlur(cv2.cvtColor(cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),.8);q0=q*k;sz=max(np.ptp(q0[:,0]),np.ptp(q0[:,1]));N=120
    def E(p):
        d=q0+p.reshape(4,2)*sz*.01;M=cv2.getPerspectiveTransform(d.astype(np.float32),np.float32([[0,0],[N,0],[N,N],[0,N]]));t=cv2.warpPerspective(g,M,(N,N),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);gx=np.abs(np.diff(t,axis=1)).clip(0,40);gy=np.abs(np.diff(t,axis=0)).clip(0,40)
        r=gy.mean(1);c=gx.mean(0);v_=-(r.std()/(r.mean()+2)+c.std()/(c.mean()+2))+.0045*(p**2).sum()/8;return v_ if np.isfinite(v_) else 9.
    best=min((minimize(E,x0,method='Powell',bounds=[(-9,9)]*8,options=dict(maxiter=5,xtol=.15,ftol=2e-4)) for x0 in(np.zeros(8),np.array([0,4,0,-4,0,-2,0,2.]),np.array([0,-4,0,4,0,2,0,-2.]))),key=lambda r:r.fun);return (q0+best.x.reshape(4,2)*sz*.01)/k,-E(np.zeros(8)),-best.fun
def uno(a_):
    k,im,q,nf=a_;h,w=im.shape[:2]
    if k not in ('11','71','5','8'): q2,e0,e1=afina(im,q);q=q2 if np.isfinite(q2).all() else q
    a,_=zhang(q,w,h,f);a=a if np.isfinite(a) else 1.;a=float(np.clip(a,.35,3.2));H=nf*3.05;W=H*a;pxm=34 if nf<9 else 27;tw=int(np.clip(W*pxm,160,900));th=int(np.clip(H*pxm,128,900));M=cv2.getPerspectiveTransform(q.astype(np.float32),np.float32([[0,0],[tw,0],[tw,th],[0,th]]));t=cv2.warpPerspective(im,M,(tw,th),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    B_,G_,R_=t[...,0],t[...,1],t[...,2];cielo=((B_>R_*1.12)&(B_>120)&(cv2.blur(np.abs(cv2.Laplacian(t.mean(2),cv2.CV_32F)),(9,9))<9))|((G_>R_*1.12)&(G_>150)&(B_>R_*1.05));verde=(G_>R_*1.03)&(G_>B_*1.18)&(t.mean(2)<150);mal=(cielo|verde|((B_>240)&(G_<20))).astype(np.float32);mal=cv2.blur(mal,(9,9))
    x0,x1,y0,y1=0,tw,0,th
    for _ in range(60):
        m=mal[y0:y1,x0:x1];dw=max(3,tw//40);dh=max(3,th//40);c=[m[:,:dw].mean(),m[:,-dw:].mean(),m[:dh].mean(),m[-dh:].mean()];i=int(np.argmax(c))
        if c[i]<.24 or (i<2 and (x1-x0)<tw*.38) or (i>1 and (y1-y0)<th*.38): break
        if i==0:x0+=dw
        elif i==1:x1-=dw
        elif i==2:y0+=dh
        else:y1-=dh
    res=float(mal[y0:y1,x0:x1].mean());t=t[y0:y1,x0:x1];nf2=nf*(y1-y0)/th;W2=W*(x1-x0)/tw;th,tw=t.shape[:2]
    L_=t.mean(2);lo=cv2.GaussianBlur(L_,(0,0),max(tw,th)*.35);t=t*(L_.mean()/np.maximum(lo,8))[...,None]**.75;p=np.percentile(t.mean(2),82);t*=min(2.3,max(.8,196/p));b,g,r=[np.percentile(t[...,i],70) for i in range(3)]
    if b>r*1.01: t[...,0]*=r/b*.985;t[...,1]*=min(1.04,(r/g+1)/2)
    return k,t.clip(0,255).astype(np.uint8),round(W2,1),round(nf2,2),res
if __name__=='__main__':
  with ProcessPoolExecutor(2) as ex:
    for k,t,W,nf,res in ex.map(uno,[(k,*v) for k,v in Q.items()]): cv2.imwrite(OUT+k+'.webp',t,[cv2.IMWRITE_WEBP_QUALITY,74]);idx[k]=[W,nf,round(res,2)]
sal={}
for l in L:
    rc=o[int(l[0])][0]
    if l[1]=='S': sal[rc]=['S',l[2],l[3]]
    else:
        k=l[1][1:] if l[1][0]=='=' else l[0]
        while k not in idx: k=[m for m in L if m[0]==k][0][1][1:]
        sal[rc]=['F',int(k),*idx[k][:2]]
json.dump(sal,open(R+'fachadas.json','w'));print(len(idx),sum(1 for v in sal.values() if v[0]=='F'),sum(os.path.getsize(OUT+x) for x in os.listdir(OUT))/1e6)
ks=list(idx);json.dump(idx,open(R+'idx.json','w'));H=[];fila=np.zeros((205,2000,3),np.uint8);x=0;n=0
for k in ks+[None]:
    if k is not None:
        t=cv2.imread(OUT+k+'.webp');s_=200/t.shape[0];t=cv2.resize(t,None,fx=s_,fy=s_,interpolation=cv2.INTER_AREA)[:,:420]
    if k is None or x+t.shape[1]>2000: H.append(fila);fila=np.zeros((205,2000,3),np.uint8);x=0
    if k is not None: fila[:200,x:x+t.shape[1]]=t;cv2.putText(fila,f"{k} {idx[k][2]}",(x+3,16),0,.5,(0,255,255),2);x+=t.shape[1]+4
for i in range(0,len(H),6): cv2.imwrite(f'/tmp/s/rec{i//6}.jpg',np.vstack(H[i:i+6]),[1,85])
print('filas',len(H))
