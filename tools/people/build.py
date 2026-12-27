# build.py: makes one trainer: skin, clothes, hair, eyes, joints and weights, written as one small file the page can load.
import sys,json,struct,math; sys.path.insert(0,'/home/claude/work/human')
import numpy as np, cv2, mh, people
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from scipy import sparse
from scipy.ndimage import gaussian_filter
srgb=lambda h: np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
smooth=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
lin=lambda c: np.where(np.asarray(c)<=.04045,np.asarray(c)/12.92,((np.asarray(c)+.055)/1.055)**2.4)
def normals(P,T):
    n=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); N=np.zeros_like(P); [np.add.at(N,T[:,i],n) for i in range(3)]; return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
class Part:
    # named columns for every corner point, and triangles
    def __init__(s,T,**A): s.T=np.asarray(T,int); s.A={k:np.asarray(v,float) for k,v in A.items()}
    def tidy(s):
        u,i=np.unique(s.T,return_inverse=True); s.T=i.reshape(-1,3); s.A={k:v[u] for k,v in s.A.items()}; return s
    def clip(s,f):
        # keep f>0, cutting through triangles so that a hem is a clean line
        T=s.T; A=s.A; n=len(f); new={}; cols={k:[v] for k,v in A.items()}; cnt=[n]; out=[]; ins=f>0
        def cut(a,b):
            k=(min(a,b),max(a,b))
            if k not in new:
                t=f[k[0]]/(f[k[0]]-f[k[1]])
                for q in cols: cols[q].append((A[q][k[0]]*(1-t)+A[q][k[1]]*t)[None])
                new[k]=cnt[0]; cnt[0]+=1
            return new[k]
        c=ins[T].sum(1); out+=T[c==3].tolist()
        for t in T[(c==1)|(c==2)]:
            t=list(t); k=[ins[x] for x in t]
            if sum(k)==1:
                i=k.index(True); a,b,d=t[i],t[(i+1)%3],t[(i+2)%3]; out.append([a,cut(a,b),cut(a,d)])
            else:
                i=k.index(False); a,b,d=t[i],t[(i+1)%3],t[(i+2)%3]; p,q=cut(a,b),cut(a,d); out+= [[p,b,d],[p,d,q]]
        return Part(out,**{k:np.concatenate(v) for k,v in cols.items()}).tidy()
    def edges(s):
        E={}
        for t in s.T:
            for i in range(3):
                a,b=t[i],t[(i+1)%3]; E[(a,b)]=1
        return [(a,b) for a,b in E if (b,a) not in E]
    def hem(s,th=.004,back=.006,shade=.8):
        # turn the edge of the cloth inwards, so it looks as thick as cloth
        E=s.edges(); 
        if not E: return s
        ids=sorted({i for e in E for i in e}); m={a:j for j,a in enumerate(ids)}; n=len(s.A['pos']); I=np.array(ids); c={k:v[I].copy() for k,v in s.A.items()}; c['pos']=c['pos']-c['nor']*th; c['col']=c['col']*shade; T=[]
        for a,b in E: T+=[[b,a,n+m[a]],[b,n+m[a],n+m[b]]]
        s.T=np.concatenate([s.T,np.array(T)]); s.A={k:np.concatenate([v,c[k]]) for k,v in s.A.items()}; return s
KEEP=['pelvis','spine05','spine04','spine03','spine02','spine01','neck01','neck02','neck03','head']
for q in 'LR': KEEP+=[b+'.'+q for b in ('clavicle','shoulder01','upperarm01','upperarm02','lowerarm01','lowerarm02','wrist')]+[f'finger{i}-{j}.{q}' for i in range(1,6) for j in range(1,4)]+[b+'.'+q for b in ('upperleg01','upperleg02','lowerleg01','lowerleg02','foot','toes','eye')]
def goal(b,R):
    while b not in KEEP:
        if b.startswith('toe'): return 'toes.'+b[-1]
        if b in ('root','pelvis.L','pelvis.R'): return 'pelvis'
        b=R[b]['parent'] or 'pelvis'
    return b
def gaussian_blur(v,A,n):
    for _ in range(n): v=.5*v+.5*(A@v)
    return v
def make(P,style):
    V,VT,F=mh.shape(P); R=mh.rig(); G=mh.groups(); nb=13380; W0=mh.weights(); W=np.zeros((len(V),len(KEEP)))
    for b,l in W0.items():
        j=KEEP.index(goal(b,R)); a=np.array(l,float).reshape(-1,2); np.add.at(W[:,j],a[:,0].astype(int),a[:,1])
    W/=np.maximum(W.sum(1,keepdims=True),1e-9)
    cube=lambda n: V[slice(G['joint-'+n][0][0],G['joint-'+n][0][1]+1)].mean(0)
    def head_of(b):
        h=R[b]['head']; 
        return cube(h['cube_name'][6:]) if h.get('strategy')=='CUBE' else V[h['vertex_indices']].mean(0)
    J={}
    for b in KEEP:
        q=b[-1].lower()
        if b=='pelvis': J[b]=cube('pelvis')
        elif b.startswith('toes'): J[b]=np.mean([head_of(f'toe{i}-1.{b[-1]}') for i in (1,2,3,4)],0)
        else: J[b]=head_of(b)
    PAR={}
    for b in KEEP: 
        p=None if b=='pelvis' else 'foot.'+b[-1] if b.startswith('toes') else 'head' if b.startswith('eye') else goal(R[b]['parent'] or 'pelvis',R)
        PAR[b]=p
    B=V[:nb].copy(); Q=[[a for a,_ in q] for g,q in F if g=='body']; T=np.array([[q[0],q[1],q[2]] for q in Q]+[[q[0],q[2],q[3]] for q in Q if len(q)==4]); N=normals(B,T); w=W[:nb]; ix=lambda *n: [KEEP.index(k) for k in n]
    uv0=np.zeros((nb,2)); [uv0.__setitem__(a,VT[b]) for g,q in F if g=='body' for a,b in q]
    tex=lambda n: (lambda im: im[np.clip(((1-uv0[:,1])*im.shape[0]).astype(int),0,im.shape[0]-1),np.clip((uv0[:,0]*im.shape[1]).astype(int),0,im.shape[1]-1)]/255.)(cv2.imread(mh.D+f'textures/mpfb_{n}.jpg',0))
    arm=w[:,[i for i,k in enumerate(KEEP) if k.startswith(('upperarm','lowerarm','wrist','finger'))]].sum(1); headw=w[:,ix('head','neck03','eye.L','eye.R')].sum(1)
    # neighbours, for smoothing cloth
    e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); A=sparse.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(nb,nb)).tocsr(); A.data[:]=1; A=sparse.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    def cloth(off,it,least):
        X=B1+N1*off[:,None]
        for _ in range(it): X=X*.45+(A@X)*.55; d=((X-B1)*N1).sum(1); X+=N1*np.maximum(least-d,0)[:,None]
        return B1+N1*np.maximum(((X-B1)*N1).sum(1),least)[:,None]
    y=B[:,1]; hgt=y.max(); wy=J['spine04'][1]; ay=J['foot.L'][1]; shL=J['upperarm01.L']; 
    s_arm=np.zeros(nb); r_arm=np.zeros(nb)
    for q in 'LR':
        a=J['upperarm01.'+q]; d=J['lowerarm01.'+q]-a; L=np.linalg.norm(d); d/=L; k=(B[:,0]>0)==(a[0]>0); s_arm[k]=((B[k]-a)@d)/L
    sleeve=lambda s0: (s0-s_arm)*.28+.35*(1-smooth(.35,.9,arm)); noarm=(.3-arm)*.2
    nk=J['neck01']; neck=lambda rx,up,dn,rz: (lambda d: (np.sqrt((d[:,0]/rx)**2+(d[:,1]/np.where(d[:,1]>0,up,dn))**2+(d[:,2]/rz)**2)-1)*rx)(B-nk)
    # cloth lies over a slightly simpler body underneath
    B1=B.copy(); at_=tex('aureolae'); sm=np.zeros(nb)
    for z_ in (-1,1): k=at_*(B[:,0]*z_>0); c__=(B*k[:,None]).sum(0)/k.sum(); sm=np.maximum(sm,np.clip(1.6*np.exp(-(np.linalg.norm(B-c__,axis=1)/.034)**2),0,1)); cr=np.exp(-((np.linalg.norm((B-(J['pelvis']+np.array([0,-.075,.05])))/np.array([.075,.09,.13]),axis=1))**2)); sm=np.maximum(sm,cr)
    for _ in range(60): B1=B1*(1-sm[:,None]*.8)+(A@B1)*(sm[:,None]*.8)
    # the densest spots are redrawn as a smooth sheet stretched from the skin around them
    from scipy.sparse.linalg import spsolve
    spot=np.zeros(nb,bool)
    for z_ in (-1,1): k=at_*(B[:,0]*z_>0); c__=(B*k[:,None]).sum(0)/k.sum(); spot|=np.linalg.norm(B-c__,axis=1)<.024
    i_=np.where(spot)[0]; o_=np.where(~spot)[0]; M_=sparse.identity(len(i_))-A[i_][:,i_]; rhs=A[i_][:,o_]@B1[o_]; B1[i_]=np.stack([spsolve(M_.tocsc(),rhs[:,c]) for c in range(3)],1)
    for _ in range(3): B1=B1*(1-sm[:,None]*.6)+(A@B1)*(sm[:,None]*.6)
    N1=normals(B1,T)
    K=style; hip=J['upperleg01.L'][1]; knee=J['lowerleg01.L'][1]
    # ---- trousers ----
    waist=wy+K['waist']; leg=np.minimum(np.minimum(waist-y,y-(ay+K['cuff'])),noarm)
    if K['fit']=='tight': lo=np.full(nb,.0035); X1=cloth(lo,10,.0028)
    else:
        t=smooth(waist,hip-.02,y); inn=smooth(.2,.9,-N[:,0]*np.sign(B[:,0]))*smooth(knee-.05,hip,y); g=(.007+K['loose']*t*(1-.62*smooth(ay+.16,ay+.03,y)))*(1-.62*inn); X1=cloth(g,90,g*.5)
    # ---- top ----
    top=np.minimum(np.minimum(np.minimum(np.minimum(y-(wy+K['hem']),nk[1]+.05-y),(.5-w[:,KEEP.index('head')])*.1),neck(*K['neck'])),sleeve(K['sleeve'])); t=smooth(nk[1]-.10,wy,y); g=K['ease'][0]+(K['ease'][1]-K['ease'][0])*t; g=np.where(arm>.3,K['ease'][2],g); X2=np.maximum(((X1-B1)*N1).sum(1),0); g=np.where(y<waist+.03,np.maximum(g,X2+.004),g); X2=cloth(g,K['drape'],np.where(y<waist+.03,np.maximum(g*.6,X2+.0035),g*.5))
    # small soft folds
    def folds(X,amp,where):
        a=np.arctan2(X[:,2]-J['spine03'][2],X[:,0]); v=np.sin(a*7+y*9)*.5+np.sin(a*11-y*23+1)*.3+np.sin(y*41+np.sin(a*3)*2.2)*.35; return X+N*(amp*where*v)[:,None]
    if K['fit']!='tight': X1=folds(X1,.0016,smooth(waist,hip,y))
    # the front of the shirt hangs flat over the small details of the body
    el_n=np.zeros(nb); np.add.at(el_n,e[:,0],np.linalg.norm(B[e[:,0]]-B[e[:,1]],axis=1)); cn_=np.zeros(nb); np.add.at(cn_,e[:,0],1); el_n/=np.maximum(cn_,1); mid=np.where((np.abs(B[:,0])<.012)&(B[:,2]>J['spine04'][2])&(np.abs(y-wy)<.12))[0]; nav=B[mid[np.argsort(el_n[mid])[:6]]].mean(0); flat_=np.linalg.norm(B-nav,axis=1)<.034
    for z_ in (-1,1): k=at_*(B[:,0]*z_>0); c__=(B*k[:,None]).sum(0)/k.sum(); flat_|=np.linalg.norm(B-c__,axis=1)<.036
    def sheet(X,m):
        a_=np.where(m)[0]; b_=np.where(~m)[0]; M2=sparse.identity(len(a_))-A[a_][:,a_]; q_=A[a_][:,b_]@X[b_]; X=X.copy(); X[a_]=np.stack([spsolve(M2.tocsc(),q_[:,c]) for c in range(3)],1); return X
    X2=sheet(X2,flat_)
    X2=folds(X2,K['fold'],smooth(nk[1]-.16,wy+.02,y)*(arm<.3))
    n1=normals(X1,T); n2=normals(X2,T)
    # ---- how open to the light every point is ----
    tree=BVHTree.FromPolygons([Vector(v) for v in B],T.tolist()); rng=np.random.default_rng(3); dirs=rng.normal(size=(40,3)); dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
    def open_(P_,N_,far=.09,bvh=tree):
        o=np.zeros(len(P_))
        for i,(p,n) in enumerate(zip(P_,N_)):
            d=dirs+n*1.02; d/=np.linalg.norm(d,axis=1,keepdims=True); h=0
            for v in d:
                k=bvh.ray_cast(Vector(p+n*.0015),Vector(v),far)[3]; h+=0 if k is None else 1-k/far
            o[i]=1-h/len(d)
        return o
    ao=open_(B,N); aoc=np.clip(ao,0,1)
    parts={}
    skin=lin(srgb(K['skin'])); red=lin(srgb(K['blush'])); mix=lambda a,b,t: a*(1-t[:,None])+b*t[:,None]
    nails=np.maximum(tex('fingernails'),tex('toenails')); kn=np.zeros(nb)
    for q in 'LR':
        for i in range(2,6): kn=np.maximum(kn,np.exp(-(np.linalg.norm(B-J[f'finger{i}-2.{q}'],axis=1)/.011)**2))
        for j,r in (('lowerarm01',.045),('toes',.05),('foot',.05)): kn=np.maximum(kn,.7*np.exp(-(np.linalg.norm(B-J[f'{j}.{q}'],axis=1)/r)**2))
    c=mix(np.repeat(skin[None],nb,0),red,.16*kn); c=mix(c,lin(srgb('F0C9BB')),.55*nails); tint=1-.5*(1-np.clip(aoc,0,1))[:,None]*np.array([.75,1.,1.1]); body_c=c*tint
    # ---- body skin: only what the clothes leave bare ----
    cut_head=nk[1]+.035; full=Part(T,pos=B,nor=N,w=w,col=body_c); full.A['hy']=(headw-.02)
    hidden=np.minimum(np.maximum(leg-.016,-1),1); hid2=top-.016; bare=-np.maximum(leg-.007,top-.007)
    ishead=headw>.5; face_t=ishead[T].any(1)
    parts['skin']=Part(T[~face_t],pos=B,nor=N,w=w,col=body_c).clip(bare)
    # ---- head, with its own picture ----
    HT=T[face_t]; hv=np.unique(HT); c0=(J['eye.L']+J['eye.R'])/2; hc=np.array([0,c0[1]+.02,J['head'][2]+.012]); az=np.degrees(np.arctan2(B[:,0],B[:,2]-hc[2])); y0,y1=B[hv,1].min(),B[hv,1].max()
    gu=lambda a: .5+.5*np.sign(a)*(1-(1-np.abs(a)/180)**1.6); u=gu(az); vv=(y-y0)/(y1-y0); pos=[];uvs=[];src=[];HT2=[];m={}
    for t in HT:
        us=u[t].copy()
        if us.max()-us.min()>.5: us[us<.5]+=1
        r=[]
        for i,a in enumerate(t):
            k=(a,round(us[i],5))
            if k not in m: m[k]=len(src); src.append(a); uvs.append((us[i],vv[a]))
            r.append(m[k])
        HT2.append(r)
    src=np.array(src); uvs=np.array(uvs); HT2=np.array(HT2); Z=1024; M=np.zeros((Z,Z,3)); NN=np.zeros((Z,Z,3)); U0=np.zeros((Z,Z,2)); AO=np.ones((Z,Z)); done=np.zeros((Z,Z),bool); RR=np.full((Z,Z),-1.)
    for t in HT2:
        for sh in (0,-1):
            p=np.c_[(uvs[t,0]+sh)*Z,(1-uvs[t,1])*Z]; a,b=np.floor(p.min(0)-1).astype(int),np.ceil(p.max(0)+1).astype(int)
            if b[0]<0 or a[0]>=Z: continue
            a=np.maximum(a,0); b=np.minimum(b,Z-1); gx,gy=np.meshgrid(np.arange(a[0],b[0]+1),np.arange(a[1],b[1]+1)); D=np.linalg.det(np.c_[p[1]-p[0],p[2]-p[0]].T)
            if abs(D)<1e-9: continue
            qx=gx+.5-p[0,0]; qy=gy+.5-p[0,1]; l1=(qx*(p[2,1]-p[0,1])-qy*(p[2,0]-p[0,0]))/D; l2=(qy*(p[1,0]-p[0,0])-qx*(p[1,1]-p[0,1]))/D; l0=1-l1-l2; e_=-.06*min(1,40/max(1,abs(D)))-.02; k=(l0>=e_)&(l1>=e_)&(l2>=e_)
            if not k.any(): continue
            L=np.stack([l0[k],l1[k],l2[k]],1); X,Y=gx[k],gy[k]; s3=src[t]; pp=L@B[s3]; rr=np.hypot(pp[:,0],pp[:,2]-hc[2]); far=rr>RR[Y,X]; L=L[far]; X=X[far]; Y=Y[far]; RR[Y,X]=rr[far]; M[Y,X]=L@B[s3]; NN[Y,X]=L@N[s3]; U0[Y,X]=L@uv0[s3]; AO[Y,X]=L@aoc[s3]; done[Y,X]=True
    idx=cv2.distanceTransformWithLabels((~done).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; lab=np.zeros(idx.max()+1,int); ys,xs=np.where(done); lab[idx[ys,xs]]=ys*Z+xs
    fill=lambda a: a.reshape(Z*Z,-1)[lab[idx]].reshape(a.shape); M,NN,U0,AO=map(fill,(M,NN,U0,AO))
    mask=lambda n,b=0: (lambda im: im[np.clip(((1-U0[...,1])*2048).astype(int),0,2047),np.clip((U0[...,0]*2048).astype(int),0,2047)])((lambda im: gaussian_filter(im,b) if b else im)(cv2.imread(mh.D+f'textures/mpfb_{n}.jpg',0)/255.))
    q=np.random.default_rng(9); noise=lambda s: (lambda a:(a-a.mean())/a.std())(gaussian_filter(q.normal(size=(Z,Z)),s,mode='wrap')); X,Y,Zz=M[...,0],M[...,1],M[...,2]; el=J['eye.L']; er=.0125*1
    eyeR=np.linalg.norm(V[slice(G['helper-l-eye'][0][0],G['helper-l-eye'][0][1]+1)]-V[slice(G['helper-l-eye'][0][0],G['helper-l-eye'][0][1]+1)].mean(0),axis=1).max()
    lipmask=mask('lips'); ly,lx=np.where(lipmask>.5); lipc=M[ly,lx].mean(0); lipw=np.abs(M[ly,lx,0]).max(); C=np.repeat(np.repeat(skin[None,None],Z,0),Z,1); mx3=lambda A_,c_,t: A_*(1-t[...,None])+np.asarray(c_)*t[...,None]; g3=lambda p,r: np.exp(-(((M-np.array(p))/np.array(r))**2).sum(-1)); aX=np.stack([np.abs(X),Y,Zz],-1); gs=lambda p,r: np.exp(-(((aX-np.array(p))/np.array(r))**2).sum(-1))
    C*=1+.022*noise(28)[...,None]*np.array([.6,1,1.2])+.012*noise(5)[...,None]
    C=mx3(C,red,np.clip(K['rosy']*gs((el[0]*1.35,lipc[1]+.024,el[2]+.01),(.022,.018,.05))+.22*gs((0,lipc[1]+.026,lipc[2]+.012),(.016,.012,.02))+.10*gs((0,lipc[1]-.03,lipc[2]),(.02,.012,.03))+.28*mask('ears',6),0,1)); C=mx3(C,lin(srgb(K['lid'])),np.clip(.30*mask('eyelids',5),0,1))
    if K.get('beard'): b_=smooth(-.012,-.03,(Y-lipc[1]-.02))*smooth(-.075,-.05,Y-lipc[1])*smooth(hc[2]-.012,hc[2]+.03,Zz)+.9*gs((0,lipc[1]+.011,lipc[2]),(.02,.006,.02)); C=mx3(C,lin(srgb('8E8480')),np.clip(b_*K['beard']*(1+.18*noise(1.1)),0,1))
    lm=gaussian_filter(lipmask,1.3); C=mx3(C,lin(srgb(K['lips'])),np.clip(lm*K['lipstick'],0,1)); C=C*(1-.38*np.clip(gaussian_filter((np.abs(Y-lipc[1])<.0011)*(lipmask>.4)*1.,1.0),0,1))[...,None]
    # brows: many short hairs along a curve
    im=np.zeros((Z,Z),np.float32); S=[(p,u_) for p,u_ in zip(M.reshape(-1,3)[::3],np.stack(np.meshgrid(np.arange(Z),np.arange(Z)),-1).reshape(-1,2)[::3])]; face=(NN[...,2]>.1); fy,fx=np.where(face); FP=np.c_[M[fy,fx,0],M[fy,fx,1]]
    from scipy.spatial import cKDTree
    kd=cKDTree(FP); at=lambda x,y_: (lambda i:(int(fx[i]),int(fy[i])))(kd.query((x,y_))[1])
    bw=K['brow']; up=el[1]+bw['up']
    for sx in (-1,1):
        for _ in range(bw['n']):
            t=q.uniform(0,1); x=(el[0]-.0165)+t*.042; yb=up+bw['arch']*math.sin(math.pi*min(1,t*1.08)**1.35)-.004*max(0,t-.62)/.38; th=bw['th']*(1-.75*t**2)*(.75+.25*min(1,t*6)); o=q.uniform(-1,1)*th; an=math.radians(78-62*min(1,t*1.5)); l=q.uniform(.004,.0072); a=at(sx*x,yb+o); b=at(sx*(x+math.cos(an)*l),yb+o+math.sin(an)*l*.55*(1 if o<th*.3 else .3)); cv2.line(im,a,b,float(q.uniform(.35,.8)),1,cv2.LINE_AA)
    C=mx3(C,lin(srgb(K['hair'][0])),np.clip(gaussian_filter(im,.7)*1.25+gaussian_filter(im,3)*.55,0,.93))
    # hairline
    HL=np.array(K['hairline']); hl=lambda a: np.interp(np.abs(a),HL[:,0],HL[:,1]); azT=np.degrees(np.arctan2(X,Zz-hc[2])); fh=Y-(c0[1]+hl(azT))+.0035*noise(3); earT=mask('ears',2); C=mx3(C,lin(srgb(K['hair'][0]))*.8,np.clip(smooth(-.004,.016,fh)*(earT<.3)*.95,0,1))
    C*=(1-.62*(1-np.clip(AO,0,1)))[...,None]*np.array([1,.97,.95]); img=(np.clip(np.where(C<=.0031308,C*12.92,1.055*np.maximum(C,1e-9)**(1/2.4)-.055),0,1)*255).astype(np.uint8)
    hw=w[src]; blink=np.zeros((len(V),3))
    for n_ in ('eye-left-closure','eye-right-closure'):
        i,d=mh.target('expression/units/'+K['race']+'/'+n_); blink[i]+=d*.1
    parts['head']=Part(HT2,pos=B[src],nor=N[src],w=hw,uv=uvs,blink=blink[src],col=np.ones((len(src),3)))
    # ---- clothes ----
    def garment(X,n,f,col,**k):
        o=.55+.45*open_(X,n,.12,BVHTree.FromPolygons([Vector(v) for v in X],T.tolist())); return Part(T,pos=X,nor=n,w=w,col=lin(srgb(col))[None]*o[:,None]).clip(f).hem(**k)
    parts['legs']=garment(X1,n1,leg,K['legcol']); parts['top']=garment(X2,n2,top,K['topcol'])
    # ---- eyes ----
    for q_ in 'LR':
        c_=J['eye.'+q_]; r=eyeR*.985; vs=[];us=[];ts=[]; n_a,n_b=14,28
        for i in range(n_a+1):
            th=math.pi*(i/n_a)**1.25*.62
            for j in range(n_b+1): a=2*math.pi*j/n_b; vs.append((math.sin(th)*math.cos(a),math.sin(th)*math.sin(a),math.cos(th))); us.append((.5+.5*math.cos(a)*th/1.95,.5+.5*math.sin(a)*th/1.95))
        for i in range(n_a):
            for j in range(n_b): a=i*(n_b+1)+j; b=a+n_b+1; ts+=[[a,b,b+1],[a,b+1,a+1]]
        vs=np.array(vs); ww=np.zeros((len(vs),len(KEEP))); ww[:,KEEP.index('eye.'+q_)]=1; p=Part(ts,pos=c_+vs*r,nor=vs,w=ww,uv=us,col=np.ones((len(vs),3)))
        if 'eyes' in parts: e0=parts['eyes']; parts['eyes']=Part(np.concatenate([e0.T,p.T+len(e0.A['pos'])]),**{k:np.concatenate([e0.A[k],p.A[k]]) for k in p.A})
        else: parts['eyes']=p
    # lashes: the thin strips that come with the body
    LQ=[(g,q) for g,q in F if 'eyelashes' in g]; m={};ps=[];us=[];ts=[]
    for g,q_ in LQ:
        r=[]
        for a,b in q_:
            if (a,b) not in m: m[(a,b)]=len(ps); ps.append(a); us.append(VT[b])
            r.append(m[(a,b)])
        ts.append(r[:3]); len(r)==4 and ts.append([r[0],r[2],r[3]])
    ps=np.array(ps); us=np.array(us); us=(us-us.min(0))/(us.max(0)-us.min(0)); hwt=np.zeros((len(ps),len(KEEP))); hwt[:,KEEP.index('head')]=1; parts['lashes']=Part(ts,pos=V[ps],nor=np.repeat([[0,0,1.]],len(ps),0),w=hwt,uv=us,blink=blink[ps],col=np.repeat(lin(srgb('1A1210'))[None],len(ps),0))
    # ---- hair ----
    earV=tex('ears'); fhv=np.where(earV>.4,-1,y-(c0[1]+hl(az))); base=lin(srgb(K['hair'][0])); lite=lin(srgb(K['hair'][1])); HB=KEEP.index('head'); el_=(y-c0[1])/(y1-c0[1]); hp=K['hairshape']
    th=hp['thick'](az,el_,fhv); capX=B+N*th[:,None]
    for _ in range(8): capX=capX*.6+(A@capX)*.4; d=((capX-B)*N).sum(1); capX+=N*np.maximum(th*.8-d,0)[:,None]
    capT=T[ishead[T].all(1)]; cn=normals(capX,capT); hc_=base[None]*(.42+.3*np.clip(cn[:,1:2],0,1)); one=np.zeros((nb,len(KEEP))); one[:,HB]=1; cap=Part(capT,pos=capX,nor=cn,w=one,col=hc_).clip(fhv-.004); caps=[cap]; bv=BVHTree.FromPolygons([Vector(v) for v in cap.A['pos']],cap.T.tolist()); ar=np.linalg.norm(np.cross(cap.A['pos'][cap.T[:,1]]-cap.A['pos'][cap.T[:,0]],cap.A['pos'][cap.T[:,2]]-cap.A['pos'][cap.T[:,0]]),axis=1); q=np.random.default_rng(4)
    sp=[];sn=[];sc=[];st=[]
    def strand(pts,ns,wd,c1,c2):
        o=len(sp); k=len(pts)
        for i,(p,n) in enumerate(zip(pts,ns)):
            d=pts[min(i+1,k-1)]-pts[max(i-1,0)]; s_=np.cross(d,n); s_/=max(1e-9,np.linalg.norm(s_)); f=i/(k-1); r=wd*(1 if f<.55 else 1-(f-.55)/.45*.85); nn=n+s_*.5; nm=n-s_*.5; sp.extend([p+s_*r,p-s_*r]); sn.extend([nn/np.linalg.norm(nn),nm/np.linalg.norm(nm)]); cc=c1*(1-f)+c2*f; sc.extend([cc,cc])
        for i in range(k-1): a=o+2*i; st.extend([[a,a+1,a+3],[a,a+3,a+2]])
    hp['grow'](locals()); 
    if len(st): caps.append(Part(st,pos=sp,nor=sn,w=np.eye(len(KEEP))[np.full(len(sp),HB)],col=np.clip(sc,0,1)))
    h=caps[0]
    for p in caps[1:]: h=Part(np.concatenate([h.T,p.T+len(h.A['pos'])]),**{k:np.concatenate([h.A[k],p.A[k]]) for k in p.A})
    parts['hair']=h
    # ---- breathing: how the chest and the belly rise ----
    ch=J['spine02']+np.array([0,.02,.09]); be=J['spine04']+np.array([0,.05,.09])
    for n_,p in parts.items():
        if n_ in ('skin','legs','top'): d=p.A['pos']; p.A['breath']=p.A['nor']*(.0085*np.exp(-(((d-ch)/np.array([.13,.10,.12]))**2).sum(1))+.0095*np.exp(-(((d-be)/np.array([.11,.085,.10]))**2).sum(1)))[:,None]
    return parts,J,PAR,img
def write(name,parts,J,PAR,img):
    # a small binary: a heading in JSON, then the numbers
    blob=b''; head={'bones':[[b,PAR[b],[round(float(x),5) for x in J[b]]] for b in KEEP],'parts':{}}
    def put(a): 
        nonlocal blob; o=len(blob); d=a.tobytes(); blob+=d+b'\0'*(-len(d)%4); return [o,a.size,a.dtype.name]
    for n,p in parts.items():
        w=p.A['w']; o=np.argsort(-w,axis=1)[:,:4]; ww=np.take_along_axis(w,o,1); ww/=np.maximum(ww.sum(1,keepdims=True),1e-9); wi=np.round(ww*255).astype(int); wi[:,0]+=255-wi.sum(1); d={'pos':put(np.c_[np.round((p.A['pos']-[0,1,0])*25000),np.zeros(len(wi))].astype('int16')),'nor':put(np.c_[np.round(p.A['nor']*127),np.zeros(len(wi))].astype('int8')),'col':put(np.c_[np.round(np.clip(p.A['col'],0,1)**.5*255),np.full(len(wi),255)].astype('uint8')),**({} if n=='hair' else {'bi':put(o.astype('uint8')),'bw':put(wi.astype('uint8'))}),'ix':put(p.T.astype('uint32' if len(wi)>65535 else 'uint16'))}
        if 'uv' in p.A: d['uv']=put(p.A['uv'].astype('float32'))
        for k in ('blink','breath'):
            if k in p.A: d[k]=put(np.c_[np.round(p.A[k]/.04*32767),np.zeros(len(wi))].astype('int16'))
        head['parts'][n]=d; print(f"  {n}: {len(wi)} points, {len(p.T)} triangles")
    h=json.dumps(head,separators=(',',':')).encode(); h+=b' '*(-len(h)%4); open(name+'.body','wb').write(struct.pack('<4sI',b'BODY',len(h))+h+blob); cv2.imwrite(name+'.webp',img[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,90]); print(name,len(h)+len(blob))
