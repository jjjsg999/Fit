import numpy as np, math
from mathutils import Vector
from build import lin,srgb,smooth
nrm=lambda v: v/max(1e-9,np.linalg.norm(v))
def bun_thick(az,el,f): return .0015+.0085*smooth(0,.045,f)+.004*smooth(.5,1,el)
def bun(L):
    # drawn back to a low bun: strands run along the head towards the knot
    q=L['q']; cap=L['cap']; bv=L['bv']; ar=L['ar']; J=L['J']; P=cap.A['pos']; N=cap.A['nor']; base,lite=L['base'],L['lite']; c0=L['c0']; back=P[:,2].min(); knot=np.array([0,c0[1]+.045,back-.012]); i=q.choice(len(cap.T),3000,p=ar/ar.sum())
    for t in cap.T[i]:
        b=q.dirichlet((1,1,1)); p=b@P[t]; n=nrm(b@N[t]); pts=[];ns=[]; lift=q.uniform(.0004,.0030); 
        for k in range(6):
            co,no,_,_=bv.find_nearest(Vector(p)); co=np.array(co); no=nrm(np.array(no)); 
            if no@(co-L['hc'])<0: no=-no
            pts.append(co+no*lift*(math.sin(math.pi*min(1,.15+k/6)))); ns.append(no); d=knot-co; 
            if np.linalg.norm(d)<.03: break
            d=d-no*(d@no); p=co+nrm(d)*.0125
        if len(pts)<3: continue
        s=q.uniform(0,1)**1.6; c=base*(1-s)+lite*s; c=c*(.55+.45*max(0,ns[0][1]*.6+.5)); L['strand'](pts,ns,q.uniform(.0013,.0026),c*.92,c)
    R=.036
    for _ in range(900):
        a=q.uniform(0,6.28); h=q.uniform(-1,1); r=math.sqrt(max(.02,1-h*h)); pts=[];ns=[]; tw=q.normal(.42,.12)
        for k in range(7):
            aa=a+k*.17; hh=np.clip(h+k*.05*tw*math.sin(aa*2),-1,1); rr=math.sqrt(max(.02,1-hh*hh)); n=np.array([math.cos(aa)*rr,math.sin(aa)*rr,-hh*.8]); w=1+.05*math.sin(aa*3+hh*5); pts.append(knot+np.array([0,0,-.012])+n*R*w*np.array([1.12,1.05,.86])+n*q.uniform(0,.0012)); ns.append(nrm(n))
        s=q.uniform(0,1)**1.6; c=(base*(1-s)+lite*s)*(.5+.5*max(0,ns[2][1]*.6+.5)); L['strand'](pts,ns,q.uniform(.0020,.0036),c,c)
    # a dark core so nothing shows through, and a plain band
    V=[];T=[]; na,nb=16,24
    for i in range(na+1):
        for j in range(nb): th=math.pi*i/na; a=2*math.pi*j/nb; V.append(knot+np.array([0,0,-.012])+np.array([math.sin(th)*math.cos(a),math.sin(th)*math.sin(a),math.cos(th)])*R*np.array([1.08,1.0,.82])*.97)
    for i in range(na):
        for j in range(nb): a=i*nb+j; b=i*nb+(j+1)%nb; T+=[[a,a+nb,b+nb],[a,b+nb,b]]
    V=np.array(V); c=knot+np.array([0,0,-.012]); n=(V-c)/np.linalg.norm(V-c,axis=1,keepdims=True); from build import Part; W=np.zeros((len(V),len(L['KEEP'] if 'KEEP' in L else __import__('build').KEEP))); W[:,__import__('build').KEEP.index('head')]=1; L['caps'].append(Part(T,pos=V,nor=n,w=W,col=np.repeat(base[None]*.4,len(V),0)))
def crop_thick(az,el,f):
    a=np.abs(az); side=smooth(.62,.30,el)*smooth(38,70,a); t=.0015+.017*smooth(0,.05,f); t=t*(1-.68*side)*(1-.45*smooth(120,165,a)*smooth(.45,.1,el)); return t
def crop(L):
    # short, with a soft side-swept top and close sides
    q=L['q']; cap=L['cap']; ar=L['ar']; P=cap.A['pos']; N=cap.A['nor']; base,lite=L['base'],L['lite']; hc=L['hc']; c0=L['c0']; top=P[:,1].max(); crown=np.array([.012,top,hc[2]-.045]); i=q.choice(len(cap.T),5200,p=ar/ar.sum())
    for t in cap.T[i]:
        b=q.dirichlet((1,1,1)); p=b@P[t]; n=nrm(b@N[t]); e=(p[1]-c0[1])/(top-c0[1]); a=abs(math.degrees(math.atan2(p[0],p[2]-hc[2]))); side=float(smooth(.66,.34,e)*smooth(35,65,a)); d=p-crown; d[1]*=.4; fr=float(smooth(.02,.075,p[2]-hc[2])*(1-side)); d=nrm(d-n*(d@n))+np.array([.75,.35*fr,.15-.55*fr])*(1-side)+np.array([0,-1,-.35])*side; d=nrm(d-n*(d@n)+q.normal(0,.16,3)); l=(.030*(1-side)+.011*side)*q.uniform(.7,1.2)*(1 if a<110 else .75)*(1-.30*fr); li=(.36*(1-side)+.10*side)*q.uniform(.5,1.3); p=p-n*.004; pts=[];ns=[]
        for k in range(5): f=k/4; o=p+d*l*f+n*(l*li*math.sin(min(1,f*1.15)*math.pi*.62))+np.array([0,-.10*l*f*f,0]); pts.append(o); ns.append(nrm(n+d*(.35*f)))
        s=q.uniform(0,1)**1.7; c=(base*(1-s)+lite*s)*(.5+.5*max(0,n[1]*.6+.5)); L['strand'](pts,ns,q.uniform(.0015,.0029)*(1-.35*side),c*.75,c)
WOMAN=dict(race='asian',skin='E3B695',blush='D98872',rosy=.40,lid='B98468',lips='B9605C',lipstick=.72,hair=('2A1A13','5B3A28'),brow=dict(n=330,up=.0192,arch=.0034,th=.0026),hairline=[(0,.066),(25,.064),(45,.050),(60,.030),(72,.006),(82,-.012),(96,.012),(112,-.006),(130,-.045),(155,-.066),(180,-.070)],
 fit='tight',waist=.045,cuff=.055,hem=-.045,neck=(.088,.11,.092,.105),sleeve=.30,ease=(.004,.014,.0045),drape=36,fold=.0012,legcol='33405F',topcol='F6F1E9',hairshape=dict(thick=bun_thick,grow=bun))
MAN=dict(race='asian',skin='D3A07C',blush='C47A62',rosy=.22,lid='A97658',lips='A9685C',lipstick=.55,beard=.16,hair=('1D1512','3E2C22'),brow=dict(n=520,up=.0186,arch=.0020,th=.0036),hairline=[(0,.064),(22,.064),(40,.056),(55,.044),(63,.020),(74,-.010),(84,-.022),(97,.010),(112,-.010),(130,-.046),(155,-.060),(180,-.064)],
 fit='loose',waist=.02,cuff=.045,hem=-.085,neck=(.082,.11,.058,.085),sleeve=.62,loose=.030,ease=(.006,.032,.0085),drape=60,fold=.0026,legcol='CFC4B1',topcol='3E5A78',hairshape=dict(thick=crop_thick,grow=crop))
