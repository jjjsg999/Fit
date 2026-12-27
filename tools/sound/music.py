# make.py: an original quiet piece for the room, played with real recorded harp, piano, strings and flute (VSCO 2 Community Edition), plus the stream and birds outside, and a bell.
import numpy as np, soundfile as sf, glob, os, re
from scipy.signal import fftconvolve, butter, sosfiltfilt, sosfilt, resample_poly
SR=44100; LIB='/home/claude/sgossner/vsco-2-ce/'; R=np.random.default_rng(5); mt=lambda f: 69+12*np.log2(f/440)
def load(f):
    a,r=sf.read(f,always_2d=True); a=a[:,:2] if a.shape[1]>1 else np.repeat(a,2,1)
    if r!=SR: a=resample_poly(a,SR,r,axis=0)
    e=np.abs(a).max(1); i=np.argmax(e>e.max()*.02); return a[max(0,i-200):]
def pitch(a,guess):
    # the names of the recordings follow different octave habits, so measure
    x=a[int(.15*SR):int(.15*SR)+16384].mean(1); x=x*np.hanning(len(x)); S=np.abs(np.fft.rfft(x,1<<17)); f=np.fft.rfftfreq(1<<17,1/SR); best=None; S=np.concatenate([S,np.zeros(1<<20)])
    for o in (-12,0,12):
        for c in np.arange(-.6,.61,.05):
            f0=440*2**((guess+o+c-69)/12); s=sum(np.log1p(S[int(round(f0*h*(1<<17)/SR))]/S.max()*50)/h**.4 for h in range(1,7)); s-=.55*sum(np.log1p(S[int(round(f0*(h-.5)*(1<<17)/SR))]/S.max()*50)/h**.4 for h in range(1,5)); 
            if best is None or s>best[0]: best=(s,guess+o+c)
    return best[1]
NN=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)
def bank(pat,rx):
    B=[]
    for f in sorted(glob.glob(LIB+pat)):
        m=re.search(rx,os.path.basename(f)); 
        if not m: continue
        a=load(f); g=NN[m[1][0]]+(1 if '#' in m[1] else 0)+12*(int(m[2])+1); B.append((pitch(a,g),a))
    print(pat,[round(b[0],1) for b in B]); return B
harp=bank('Strings/Harp/*.wav',r'_([A-G]#?)(\d)_'); piano=bank('Keys/Upright Nr1/*_pp_RR1.wav',r'_([A-G]#?)(\d)_'); flute=bank('Woodwinds/Flute/susNV/*v1_1.wav',r'_([A-G]#?)(\d)_') or bank('Woodwinds/Flute/susNV/*.wav',r'_([A-G]#?)(\d)_'); 
cello=bank('Strings/Cello Section/susvib/*v1*.wav',r'_([A-G]#?)(\d)_'); viola=bank('Strings/Viola Section/susvib/*v1*.wav',r'_([A-G]#?)(\d)_')
def shift(a,semi):
    k=2**(semi/12); n=int(len(a)/k)-2; x=np.arange(n)*k; i=x.astype(int); f=(x-i)[:,None]; return a[i]*(1-f)+a[i+1]*f
BAR=4.0; BARS=32; LEN=BAR*BARS; N=int((LEN+9)*SR); dry=np.zeros((N,2)); wet=np.zeros((N,2))
def note(b,m,t,d,v,rel=.6,att=.004,pan=0.,send=.5,dark=None):
    p,a=min(b,key=lambda q:abs(q[0]-m)); s=shift(a,m-p); n=int((d+rel)*SR); s=s[:n].copy()
    if len(s)<n and d>2.5: # held notes go round the middle of the recording again, softly joined
        L=len(s); c=int(.5*SR); a0,a1=int(L*.3),int(L*.8); body=s[a0:a1]; o=s[:a1].copy()
        while len(o)<n: w=np.linspace(0,1,c)[:,None]; o[-c:]=o[-c:]*np.sqrt(1-w)+body[:c]*np.sqrt(w); o=np.concatenate([o,body[c:]])
        s=o[:n]
    e=np.ones(len(s)); k=min(len(s),int(att*SR)); e[:k]*=np.sin(np.linspace(0,np.pi/2,k)); k=min(len(s),int(rel*SR)); e[-k:]*=np.cos(np.linspace(0,np.pi/2,k))**2; s*=e[:,None]*v/ (np.abs(a).max()+1e-9)
    if dark: s=sosfilt(butter(2,dark,'lp',fs=SR,output='sos'),s,axis=0)
    s=s*np.array([np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4)])*1.41; i=int(max(0,t)*SR); s=s[:max(0,N-i)]; dry[i:i+len(s)]+=s*(1-send*.5); wet[i:i+len(s)]+=s*send
H=[('D',[38,45,50,57,62,64,69]),('Bm',[35,42,50,57,59,64,66]),('G',[31,43,50,55,59,66,69]),('A',[33,45,52,57,59,64,69])]; seq=[0,1,2,3, 0,2,1,3, 2,0,1,3, 2,1,2,0]
hz=lambda s=.03: R.normal(0,s)
for i,c in enumerate(seq):
    t=i*2*BAR; ch=H[c][1]; full=.75 if i<4 else 1.
    note(cello,ch[0]+12 if ch[0]<36 else ch[0],t-.3 if i else 0,8.0,.105*full,rel=2.2,att=1.6,pan=-.3,send=.75,dark=900); note(viola,ch[3],t+.1,7.9,.075*full,rel=2.4,att=2.0,pan=.35,send=.8,dark=1300); note(viola,ch[4],t+.2,7.8,.06*full,rel=2.4,att=2.2,pan=.1,send=.8,dark=1300)
    pat=[(0,1),(1,3),(2,4),(3,5),(4.5,6),(6,5),(7,4)] if i%2==0 else [(0,1),(1,2),(2.5,4),(4,6),(5,5),(6.5,3)]
    for b,k in pat: note(harp,ch[k],t+b+hz(),4.2,(.17 if b==0 else .115)*R.uniform(.8,1.1),rel=1.6,pan=(-.45+.15*k)*.7,send=.65,dark=3800)
# the tune: only D, E, G, A and B, with plenty of room between phrases
mel=[(0.5,69,2.5),(3,71,1),(4,74,3.5),(9,76,2),(11,74,1),(12,71,3.5),(17,69,2),(19,67,1),(20,69,3),(25,71,1.5),(26.5,69,1.5),(28,64,3.6),
     (32.5,74,2.5),(35,76,1),(36,79,3.4),(41,78 if 0 else 76,2),(43,74,1),(44,76,3.4),(49,74,1.5),(50.5,71,1.5),(52,69,3.4),(57,71,1),(58,69,2),(60,69,3.6)]
for b,m,d in mel: note(piano,m,b+hz(.02),d+1.2,.20*R.uniform(.85,1.08),rel=1.4,pan=.12,send=.7,dark=2600); R.uniform()<.34 and note(piano,m-12,b+.02,d+1,.09,rel=1.2,pan=.05,send=.7,dark=2200)
fl=[(64.5,69,3.2),(68,71,1.4),(69.5,74,4),(76,76,1.8),(78,74,1.2),(79.5,71,3.6),(86,69,1.6),(87.8,67,1.4),(89.5,69,4.2)]
for b,m,d in fl: note(flute,m,b,d,.085,rel=.9,att=.22,pan=-.12,send=.85,dark=2400)
end=[(96.5,79,2.2),(99,76,1),(100,74,3.2),(105,76,1.6),(106.6,74,1.4),(108,71,3.4),(112.5,69,2),(114.6,71,1.2),(116,74,3.4),(121,69,1.4),(122.5,67,1.4),(124,69,3.8)]
for b,m,d in end: note(piano,m,b+hz(.02),d+1.2,.18*R.uniform(.85,1.08),rel=1.4,pan=.12,send=.7,dark=2500)
for b,m in [(47.5,81),(63.6,86),(95.5,83),(110.5,88),(127,86)]: note(harp,m,b,3,.06,rel=1.5,pan=.5,send=.9,dark=5000)
def ir(sec,tau,lo,hi,seed):
    q=np.random.default_rng(seed); n=int(sec*SR); t=np.arange(n)/SR; x=q.normal(size=(n,2))*np.exp(-t/tau)[:,None]; x[:int(.018*SR)]*=np.linspace(0,1,int(.018*SR))[:,None]; x=sosfilt(butter(1,[lo,hi],'bp',fs=SR,output='sos'),x,axis=0); return x/np.sqrt((x**2).sum(0))
I=ir(5,1.25,180,3600,2); rv=np.stack([fftconvolve(wet[:,c],I[:,c])[:N] for c in (0,1)],1); x=dry+rv*.62
# the ringing after the end belongs to the beginning of the next time round
L=int(LEN*SR); y=x[:L].copy(); y[:N-L]+=x[L:]; y=sosfiltfilt(butter(1,38,'hp',fs=SR,output='sos'),y,axis=0); y*=.11/np.sqrt((y**2).mean()); print('music peak',np.abs(y).max()); y=np.tanh(y*1.05)/1.05; sf.write('music.wav',y,SR)
# ---- outside: a small stream, a little wind, a bird now and then ----
S=int(47*SR); F=int(3*SR); q=np.random.default_rng(8); n=S+F; amb=np.zeros((n,2)); t=np.arange(n)/SR
slow=lambda f,s: (lambda z: (z-z.min())/(z.max()-z.min()))(np.interp(t,np.arange(int(n/SR*f)+3)/f,np.random.default_rng(s).normal(size=int(n/SR*f)+3)))
for c in (0,1):
    w=np.random.default_rng(20+c).normal(size=n)
    for lo,hi,g,s in ((250,700,.5,1),(700,1600,.36,2),(1600,3600,.17,3),(3600,7000,.05,4)): amb[:,c]+=sosfilt(butter(2,[lo,hi],'bp',fs=SR,output='sos'),w)*g*(.55+.45*slow(1.3+s*.5,s*7+c))
    amb[:,c]+=sosfilt(butter(2,[90,320],'bp',fs=SR,output='sos'),w)*.55*slow(.16,40)**2
for _ in range(620): # drops and bubbles
    a=q.uniform(0,n/SR-.2); f=q.uniform(420,1500); d=q.uniform(.02,.07); k=np.arange(int(d*SR))/SR; s=np.sin(2*np.pi*(f*k+f*q.uniform(1.,4.)*k*k))*np.sin(np.pi*k/d)**2*q.uniform(.02,.11); i=int(a*SR); p=q.uniform(.25,.75); amb[i:i+len(s),0]+=s*(1-p); amb[i:i+len(s),1]+=s*p
bird=np.zeros((n,2))
def chirp(at,notes,p,g):
    for o,f1,f2,d,v in notes:
        k=np.arange(int(d*SR))/SR; u=k/d; f=f1+(f2-f1)*u+v*np.sin(2*np.pi*28*k); s=np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*u)**.8*g; i=int((at+o)*SR); s=s[:max(0,n-i)]; bird[i:i+len(s),0]+=s*(1-p); bird[i:i+len(s),1]+=s*p
warble=lambda b: [(0,b,b*1.02,.42,8),(.50,b*1.12,b*1.5,.07,0),(.60,b*1.5,b*1.2,.09,60),(.72,b*1.35,b*.98,.13,0)]; tick=lambda b: [(i*.19,b,b*1.18,.055,0) for i in range(4)]
for a,k,b,p,g in ((3.2,warble,2300,.72,.05),(11.5,tick,3900,.25,.026),(17.8,warble,2150,.35,.032),(25.4,tick,4300,.8,.022),(31.,warble,2420,.66,.045),(39.6,tick,3700,.2,.026)): chirp(a,k(b),p,g)
J=ir(2.6,.55,500,7000,3); bird=bird*.55+np.stack([fftconvolve(bird[:,c],J[:,c])[:n] for c in (0,1)],1)*.55; amb=amb/np.sqrt((amb**2).mean())*.045+bird*1.1; w=np.linspace(0,1,F)[:,None]; o=amb[:S].copy(); o[:F]=amb[:F]*np.sqrt(w)+amb[S:S+F]*np.sqrt(1-w); sf.write('garden.wav',o,SR)
# ---- a small temple bell ----
t=np.arange(int(8*SR))/SR; b=np.zeros((len(t),2))
for c,det in ((0,0),(1,.6)):
    for r,g,tau in ((1,.6,3.2),(1.0021,.42,3.0),(2.74,.26,1.7),(2.748,.18,1.6),(5.18,.10,.8),(8.2,.04,.35)): b[:,c]+=g*np.sin(2*np.pi*(523.25*r+det)*t+r)*np.exp(-t/tau)
b*=np.minimum(1,t/.004)[:,None]; b*=np.clip((8-t)/2,0,1)[:,None]; sf.write('bell.wav',b/np.abs(b).max()*.4,SR)
