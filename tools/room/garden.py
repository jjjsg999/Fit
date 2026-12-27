# garden.py: the garden outside the inn's window. Everything is grown in code. z up, the window faces +y.
import bpy, numpy as np, math
from mathutils import Vector, Matrix
R=np.random.default_rng(7); HAZE=[(.90,1.0,.42),.36]
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mesh(n,V,F,m=None,smooth=False):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(map(float,v)) for v in V],[],F); me.update()
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if m: me.materials.append(m)
    return link(bpy.data.objects.new(n,me))
def mat(n,col,rough=.6,spec=.4,trans=0,var=0,noise=None,bump=0,emit=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=N['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec; src=None
    if noise or var:
        ramp=N.new('ShaderNodeMix'); ramp.data_type='RGBA'; a=[c*(1-var) for c in col]; z=[min(1,c*(1+var)) for c in col]
        if noise:
            t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=noise; t.inputs['Detail'].default_value=8; c=N.new('ShaderNodeTexCoord'); L.new(c.outputs['Object'],t.inputs['Vector']); f=t.outputs[0]
            if bump: bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.05; L.new(f,bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
        else: i=N.new('ShaderNodeObjectInfo'); f=i.outputs['Random']
        L.new(f,ramp.inputs['Factor']); ramp.inputs['A'].default_value=(*a,1); ramp.inputs['B'].default_value=(*z,1); L.new(ramp.outputs['Result'],b.inputs['Base Color']); src=ramp.outputs['Result']
    if trans:
        t=N.new('ShaderNodeBsdfTranslucent'); mx=N.new('ShaderNodeMixShader'); mx.inputs[0].default_value=trans; L.new(b.outputs[0],mx.inputs[1]); L.new(t.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],N['Material Output'].inputs['Surface'])
        h=N.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value=1.5; h.inputs['Saturation'].default_value=1.12; h.inputs['Color'].default_value=(*col,1); L.new(h.outputs[0],t.inputs['Color']); 
        if src: L.new(src,h.inputs['Color'])
    return m
# ---- leaves ----
def leaf_shape(kind):
    if kind=='maple':
        pts=[]; lob=[(-128,.52),(-80,.78),(-38,.95),(0,1.08),(38,.95),(80,.78),(128,.52)]
        for i,(a,r) in enumerate(lob):
            if i: pts.append(((lob[i-1][0]+a)/2,.34))
            pts.append((a,r))
        P=[(0,-.12,0)]+[(math.sin(math.radians(a))*r,math.cos(math.radians(a))*r,-.12*r*r) for a,r in pts]; F=[(0,i,i+1) for i in range(1,len(P)-1)]; return np.array(P),F
    w=.34; P=[(0,-.6,0),(w*.8,-.2,-.05),(w,.15,-.06),(w*.55,.55,-.05),(0,.95,-.08),(-w*.55,.55,-.05),(-w,.15,-.06),(-w*.8,-.2,-.05)]; return np.array(P),[tuple(range(8))]
def spray(n,kind,count,size,spread,m,flat=.35):
    P,F=leaf_shape(kind); V=[];G=[]
    for _ in range(count):
        a=R.uniform(0,2*math.pi); r=spread*math.sqrt(R.uniform()); p=np.array([math.cos(a)*r,math.sin(a)*r,R.normal(0,spread*.22)]); q=Matrix.Rotation(R.uniform(0,6.28),3,'Z')@Matrix.Rotation(R.normal(0,flat),3,'X')@Matrix.Rotation(R.normal(0,flat),3,'Y'); s=size*R.uniform(.7,1.25); b=len(V)
        for v in P: V.append(np.array(q@Vector(v*s))+p)
        G+= [tuple(i+b for i in f) for f in F]
    o=mesh(n,V,G,m); return o
def scatter(n,child,pts,nrm,size):
    # one small triangle for each spray. Blender puts a copy of the child on each.
    V=[];F=[]
    for p,d,s in zip(pts,nrm,size):
        d=Vector(d).normalized(); t=d.orthogonal().normalized(); t=Matrix.Rotation(R.uniform(0,6.28),3,d)@t; b=d.cross(t); i=len(V); k=s*.05
        V+=[tuple(Vector(p)+t*k),tuple(Vector(p)+b*k),tuple(Vector(p)-t*k),tuple(Vector(p)-b*k)]; F.append((i,i+1,i+2,i+3))
    o=mesh(n,V,F); o.instance_type='FACES'; o.use_instance_faces_scale=True; o.instance_faces_scale=1/(math.sqrt(2)*.05)*1.0; o.show_instancer_for_render=False; child.parent=o; return o
# ---- trees ----
def tube(P,Rr,k=9):
    V=[];F=[]; P=[Vector(p) for p in P]; up=None
    for i,p in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); u=(up-d*up.dot(d)).normalized() if up else d.orthogonal().normalized(); up=u; v=d.cross(u)
        for j in range(k):
            a=2*math.pi*j/k; w=Rr[i]*(1+.09*math.sin(a*3+i*.6)); V.append(p+u*math.cos(a)*w+v*math.sin(a)*w)
    for i in range(len(P)-1):
        for j in range(k): F.append((i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j))
    return V,F
def tree(base,h,lean=(0,0),spread=1.,levels=4,r0=.12,bend=.35,seed=1,first=None,up=.25):
    q=np.random.default_rng(seed); V=[];F=[];tips=[]
    def grow(p,d,L,r,l):
        n=6 if l else 9; pts=[Vector(p)]; rr=[r]; dd=Vector(d).normalized()
        for i in range(n):
            dd=(dd+Vector(q.normal(0,bend/ (2.2 if l==0 else 1.5),3))*.5+Vector((0,0,up*.12))).normalized(); pts.append(pts[-1]+dd*(L/n)); rr.append(r*(1-(i+1)/n*.42))
        a,b=tube(pts,rr,10 if l<2 else 6 if l<3 else 4); o=len(V); V.extend(a); F.extend([tuple(i+o for i in f) for f in b])
        if l>=levels-1:
            for t in pts[2:]: tips.append((t,dd))
        if l>=levels: return
        k=3 if l else 4
        for i in range(k+(l>0)):
            t=pts[min(n,int(n*(.45+.55*(i+1)/(k+(l>0)))))]; az=q.uniform(0,6.28) if first is None or l else first[i%len(first)]; side=Vector((math.cos(az),math.sin(az),q.uniform(-.05,.35))); nd=(dd*.55+side*spread).normalized(); grow(t,nd,L*q.uniform(.55,.78),rr[-1]*q.uniform(.55,.8),l+1)
    grow(Vector(base),Vector((lean[0],lean[1],1)),h,r0,0); return V,F,tips
def build(season='summer'):
    G=dict(summer=dict(a=(.10,.24,.035),b=(.18,.34,.05),c=(.05,.14,.03),d=(.22,.38,.07),moss=(.08,.16,.03)),autumn=dict(a=(.62,.20,.03),b=(.72,.38,.05),c=(.50,.06,.02),d=(.70,.48,.09),moss=(.16,.17,.04)))[season]
    bark=mat('bark',(.20,.16,.12),.9,.2,noise=9,var=.45,bump=.8); bark2=mat('bark2',(.10,.075,.055),.9,.2,noise=12,var=.4,bump=.8)
    L=[mat('leaf'+k,G[k],.45,.35,.55,var=.32) for k in 'abcd']
    # the slope
    nx,ny=90,70; xs=np.linspace(-16,16,nx); ys=np.linspace(1.4,22,ny); H=lambda x,y: -.9+.02*y+ .62*max(0,y-5.2)**1.05*(1+.12*math.sin(x*.7))+.18*math.sin(x*1.3+y)+.12*math.sin(x*2.9-y*1.7)+.5*max(0,1-abs(y-2.35)/.95); V=[(x,y,H(x,y)) for y in ys for x in xs]; F=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]; mesh('slope',V,F,mat('moss',G['moss'],.95,.1,noise=3,var=.6,bump=.9),True)
    # rocks along a stream
    rock=mat('rock',(.20,.20,.19),.75,.35,noise=4,var=.45,bump=.7); rock2=mat('rockw',(.27,.23,.18),.75,.35,noise=4,var=.45,bump=.7)
    def stone(p,s,m):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1,location=p); o=bpy.context.object; f=R.uniform(0,9,3)
        for v in o.data.vertices: c=v.co; k=1+.22*math.sin(c.x*2.3+f[0])*math.cos(c.y*2.1+f[1])+.13*math.sin(c.z*4+f[2])+.05*math.sin(c.x*7+c.y*6); v.co=c*k
        o.scale=(s*R.uniform(.8,1.4),s*R.uniform(.7,1.1),s*R.uniform(.55,.85)); o.rotation_euler=(R.uniform(-.2,.2),R.uniform(-.2,.2),R.uniform(0,6)); o.data.materials.append(m); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    for _ in range(85):
        x=R.uniform(-8,8); y=R.choice([R.normal(3.4,.35),R.normal(5.6,.5)]); s=R.uniform(.14,.5); stone((x,y,H(x,y)+s*.18),s,rock if R.uniform()<.75 else rock2)
    for m in (rock,rock2):
        N=m.node_tree.nodes; Lk=m.node_tree.links; b=N['Principled BSDF']; src=b.inputs['Base Color'].links[0].from_socket; g=N.new('ShaderNodeNewGeometry'); sx=N.new('ShaderNodeSeparateXYZ'); Lk.new(g.outputs['Normal'],sx.inputs[0]); t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=2.2; t.inputs['Detail'].default_value=6; Lk.new(g.outputs['Position'],t.inputs['Vector']); ad=N.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; Lk.new(t.outputs[0],ad.inputs[0]); ad.inputs[1].default_value=1.5; Lk.new(sx.outputs[2],ad.inputs[2]); mr=N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=1.45; mr.inputs['From Max'].default_value=1.72; mr.inputs['To Max'].default_value=.85; Lk.new(ad.outputs[0],mr.inputs['Value']); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; Lk.new(mr.outputs[0],mx.inputs['Factor']); Lk.new(src,mx.inputs['A']); mx.inputs['B'].default_value=(*G['moss'],1); Lk.new(mx.outputs['Result'],b.inputs['Base Color'])
    w=bpy.data.materials.new('water'); w.use_nodes=True; b=w.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.03,.06,.05,1); b.inputs['Roughness'].default_value=.06; n=w.node_tree.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=5; bp=w.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25; w.node_tree.links.new(n.outputs[0],bp.inputs['Height']); w.node_tree.links.new(bp.outputs[0],b.inputs['Normal']); mesh('stream',[(-16,3.2,-.72),(16,3.2,-.72),(16,5.9,-.72),(-16,5.9,-.72)],[(0,1,2,3)],w)
    # a stone lantern, turned on a lathe with six sides
    st=mat('granite',(.42,.41,.38),.85,.2,noise=16,var=.35,bump=.5)
    def ring(prof,x,y,z,k,m,s=1):
        V=[];F=[]
        for r,h in prof:
            for j in range(k): a=2*math.pi*(j+.5)/k; V.append((x+math.cos(a)*r*s,y+math.sin(a)*r*s,z+h*s))
        for i in range(len(prof)-1):
            for j in range(k): F.append((i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j))
        F.append(tuple(range((len(prof)-1)*k,len(prof)*k))); return mesh('lantern',V,F,m)
    lx,ly=2.35,6.7; lz=H(lx,ly)-.1; ring([(.30,0),(.32,.12),(.22,.2),(.12,.26),(.10,.4),(.11,.75),(.14,.86),(.27,.95),(.29,1.03),(.16,1.05)],lx,ly,lz,16,st,1.05); ring([(.17,1.05),(.17,1.33),(.15,1.35)],lx,ly,lz,6,st,1.05); ring([(.40,1.33),(.42,1.38),(.24,1.52),(.09,1.62),(.05,1.64),(.09,1.70),(.07,1.79),(.01,1.87)],lx,ly,lz,6,st,1.05); em=mat('glow',(1,.75,.4)); e=em.node_tree.nodes['Principled BSDF']; e.inputs['Emission Color'].default_value=(1,.62,.25,1); e.inputs['Emission Strength'].default_value=5; ring([(.10,1.1),(.10,1.28)],lx,ly-.09,lz,4,em,1.05)
    # the old tree by the window, then the wood behind
    S={k:spray('sp'+k,'maple',24,.058,.30,m) for k,m in zip('abcd',L)}; B={k:spray('bg'+k,'oval',60,.062,.5,m,.7) for k,m in zip('abcd',L)}
    put={('S',k):[[],[],[]] for k in 'abcd'}; put.update({('B',k):[[],[],[]] for k in 'abcd'})
    def leaves(tips,kind,ks,per,size,jit):
        for t,d in tips:
            for _ in range(per):
                k=ks[R.integers(len(ks))]; a=put[(kind,k)]; a[0].append(tuple(t+Vector(R.normal(0,jit,3)))); a[1].append(tuple(Vector((R.normal(0,.35),R.normal(0,.35)-.12,1)))); a[2].append(size*R.uniform(.7,1.3))
    V,F,T=tree((-1.25,3.4,-.95),2.35,(-.14,.02),1.05,4,.2,.55,seed=int(__import__('os').environ.get('TS','41')),first=[2.9,.2,3.7,6.0],up=.55); mesh('oldtree',V,F,bark,True); T=[t for t in T if t[0].z>.75 and R.uniform()<.8]; leaves(T,'S','abd',1,.92,.2)
    for i,(x,y,h,sd) in enumerate([(-5.2,4.6,2.3,3),(5.4,4.4,2.5,4),(-3.4,7.6,1.7,5),(4.6,8.2,1.8,6),(-7.5,8.,2.,8),(7.9,7.6,1.9,9),(.6,9.6,1.7,10),(-1.6,12,1.8,12),(3.,12.5,1.8,14)]):
        V,F,T=tree((x,y,H(x,y)-.1),h,(R.uniform(-.15,.15),0),.8,4,.13,.3,seed=sd); mesh('tree%d'%i,V,F,bark2,True); leaves(T,'S','abcd',1,1.5+.06*y,.3)
    n=3600; x=R.uniform(-15,15,n); y=6+15*R.uniform(0,1,n)**.8
    for a,b in zip(x,y): k='abcd'[R.integers(4)]; q=put[('B',k)]; q[0].append((a,b,H(a,b)+R.uniform(.1,1.9)*(.35+.05*b))); q[1].append((R.normal(0,.5),-.7+R.normal(0,.4),1)); q[2].append(R.uniform(1.,2.1))
    n=420; x=R.uniform(-9,9,n); y=R.uniform(1.6,6.4,n)
    for a,b in zip(x,y):
        if 3.1<b<5.9 and R.uniform()<.8: continue
        k='ac'[R.integers(2)]; q=put[('B',k)]; q[0].append((a,b,H(a,b)+R.uniform(.02,.28))); q[1].append((R.normal(0,.5),R.normal(0,.5),1)); q[2].append(R.uniform(.35,.75))
    for (kd,k),(p,d,s) in put.items():
        if p: scatter('at'+kd+k,(S if kd=='S' else B)[k],p,d,s)
        else: (S if kd=='S' else B)[k].hide_render=True
    haze(); print('sprays',{a+b:len(v[0]) for (a,b),v in put.items()})
def haze():
    for m in bpy.data.materials:
        if not m.node_tree: continue
        N=m.node_tree.nodes; L=m.node_tree.links; o=N.get('Material Output'); k=o.inputs['Surface'].links
        if not k: continue
        src=k[0].from_socket; cd=N.new('ShaderNodeCameraData'); mr=N.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs['From Min'].default_value=11; mr.inputs['From Max'].default_value=27; mr.inputs['To Max'].default_value=HAZE[1]; lp=N.new('ShaderNodeLightPath'); mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*HAZE[0],1); e.inputs[1].default_value=2.0; mx=N.new('ShaderNodeMixShader'); L.new(cd.outputs['View Distance'],mr.inputs['Value']); L.new(mr.outputs[0],mu.inputs[0]); L.new(lp.outputs['Is Camera Ray'],mu.inputs[1]); L.new(mu.outputs[0],mx.inputs[0]); L.new(src,mx.inputs[1]); L.new(e.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs['Surface'])
def light():
    s=bpy.context.scene; w=bpy.data.worlds.new('sky'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.80,.90,1,1); b.inputs[1].default_value=2.1
    l=bpy.data.lights.new('sun','SUN'); l.energy=15; l.angle=.03; l.color=(1,.93,.78); o=link(bpy.data.objects.new('sun',l)); o.rotation_euler=Vector((.55,-.95,-1)).to_track_quat('-Z','Y').to_euler(); return o
