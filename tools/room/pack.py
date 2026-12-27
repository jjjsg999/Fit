# pack.py: turns the finished renders into what the page loads
import cv2,numpy as np,os,sys
R='/home/claude/work/room/'; O='/home/claude/fit/public/room/'
for s in ('summer','autumn'):
    f=R+f'env-{s}.hdr'
    if os.path.exists(f):
        a=cv2.imread(f,cv2.IMREAD_UNCHANGED)[...,::-1]; a=cv2.resize(a,(64,32),interpolation=cv2.INTER_AREA).astype('float32'); np.roll(a[::-1],-16,axis=1).copy().tofile(O+f'env-{s}.bin'); print(s,'env mean',a.mean((0,1)),'max',a.max())
    f=R+f'garden-{s}.png'
    if os.path.exists(f):
        a=cv2.imread(f,cv2.IMREAD_UNCHANGED).astype('float32')/65535; g=cv2.GaussianBlur(a,(0,0),1.1); m=a.mean(-1,keepdims=True); a=g; a=m*0+a; a=np.clip(a,0,1)**.80; b=cv2.GaussianBlur(np.clip(a-.62,0,1),(0,0),16); a=np.clip(1-(1-a)*(1-b*.55),0,1); h=cv2.cvtColor(a,cv2.COLOR_BGR2HSV); h[...,1]=np.clip(h[...,1]*1.10,0,1); a=cv2.cvtColor(h,cv2.COLOR_HSV2BGR); cv2.imwrite(O+f'garden-{s}.webp',(a*255+.5).astype('uint8'),[cv2.IMWRITE_WEBP_QUALITY,82])
    for k in ('wide','tall'):
        f=R+f'{k}-{s}.png'
        if os.path.exists(f):
            a=cv2.imread(f,cv2.IMREAD_UNCHANGED).astype('float32')/65535; rng=np.random.default_rng(1); a[...,:3]+=(rng.uniform(-.5,.5,a.shape[:2]))[...,None]/255; cv2.imwrite(O+f'{k}-{s}.webp',(np.clip(a,0,1)*255+.5).astype('uint8'),[cv2.IMWRITE_WEBP_QUALITY,88]); print(k,s,a.shape)
os.system('ls -la '+O)
