# room.py: an original room in a Japanese inn: cedar, paper lanterns, a wide garden window, a raised tatami corner. Metres, z up, window at y=0, camera at -y.
import bpy, numpy as np, math
from mathutils import Vector, Matrix
R=np.random.default_rng(11); link=lambda o:(bpy.context.scene.collection.objects.link(o),o)[1]
def nodes(m): return m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
def plain(n,c,r=.6,s=.4,**k):
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L,b=nodes(m); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Specular IOR Level'].default_value=s
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def wood(n,a,b_,r=.5,axis='X',scale=1.,coat=0,ring=1.,plank=.12,s=.4):
    # long grain along one axis; every board has its own shade and its own place in the grain
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L,b=nodes(m); g=N.new('ShaderNodeNewGeometry'); mp=N.new('ShaderNodeMapping'); L.new(g.outputs['Position'],mp.inputs['Vector']); st={'X':(.9,16,16),'Y':(16,.9,16),'Z':(16,16,.9)}[axis]; mp.inputs['Scale'].default_value=[v*scale for v in st]
    rnd=N.new('ShaderNodeVectorMath'); rnd.operation='ADD'; cr=N.new('ShaderNodeCombineXYZ'); ml=N.new('ShaderNodeMath'); ml.operation='MULTIPLY'; ml.inputs[1].default_value=57; L.new(g.outputs['Random Per Island'],ml.inputs[0]); [L.new(ml.outputs[0],cr.inputs[i]) for i in range(3)]; L.new(mp.outputs[0],rnd.inputs[0]); L.new(cr.outputs[0],rnd.inputs[1])
    t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=1; t.inputs['Detail'].default_value=7; t.inputs['Roughness'].default_value=.62; t.inputs['Distortion'].default_value=.7*ring; L.new(rnd.outputs[0],t.inputs['Vector']); f=N.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value=5; f.inputs['Detail'].default_value=4; L.new(rnd.outputs[0],f.inputs['Vector'])
    mr=N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=.34; mr.inputs['From Max'].default_value=.68; L.new(t.outputs[0],mr.inputs['Value']); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs['A'].default_value=(*a,1); mx.inputs['B'].default_value=(*b_,1); L.new(mr.outputs[0],mx.inputs['Factor'])
    h=N.new('ShaderNodeHueSaturation'); v=N.new('ShaderNodeMapRange'); v.inputs['To Min'].default_value=1-plank*2; v.inputs['To Max'].default_value=1+plank*2; L.new(g.outputs['Random Per Island'],v.inputs['Value']); L.new(v.outputs[0],h.inputs['Value']); L.new(mx.outputs['Result'],h.inputs['Color']); L.new(h.outputs[0],b.inputs['Base Color'])
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.10; bp.inputs['Distance'].default_value=.002; L.new(f.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal']); b.inputs['Roughness'].default_value=r; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.12; b.inputs['Specular IOR Level'].default_value=s; return m
class Mesh:
    def __init__(s): s.V=[];s.F=[]
    def box(s,x0,x1,y0,y1,z0,z1,b=0):
        i=len(s.V); s.V+=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]; s.F+=[tuple(i+j for j in f) for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]; return s
    def done(s,n,m,bevel=.003):
        me=bpy.data.meshes.new(n); me.from_pydata(s.V,[],s.F); me.update(); me.materials.append(m); o=link(bpy.data.objects.new(n,me))
        if bevel: b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=2; b.limit_method='ANGLE'
        return o
def lathe(n,prof,p,m,k=40):
    V=[];F=[]
    for r,h in prof:
        for j in range(k): a=2*math.pi*j/k; V.append((p[0]+math.cos(a)*r,p[1]+math.sin(a)*r,p[2]+h))
    for i in range(len(prof)-1):
        for j in range(k): F.append((i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j))
    me=bpy.data.meshes.new(n); me.from_pydata(V,[],F); me.polygons.foreach_set('use_smooth',[True]*len(F)); me.materials.append(m); return link(bpy.data.objects.new(n,me))
W=5.0; H=2.78; BACK=-9.6       # half width, height, how far the room goes behind the camera
WX=2.86; Z0=.15; Z1=2.42       # the window: half width, sill, top
def build():
    cedar=wood('cedar',(.50,.29,.165),(.64,.41,.245),.45,'Z',ring=1.1); beam=wood('beam',(.45,.25,.14),(.57,.35,.20),.42,'X'); ceil=wood('ceil',(.58,.37,.21),(.70,.49,.30),.5,'X',plank=.08); floor=wood('floor',(.115,.042,.020),(.235,.095,.045),.27,'X',ring=.8,plank=.16,s=.5,coat=.25); dark=wood('dark',(.055,.028,.018),(.10,.05,.03),.35,'X')
    wall=plain('plaster',(.74,.66,.54),.92,.1); metal=plain('rail',(.30,.28,.26),.35,.5,Metallic=.9); black=plain('lacquer',(.012,.010,.010),.12,.6)
    # floor boards
    b=Mesh(); y=-9.5; w=.135
    while y<-.02:
        x=-W-R.uniform(0,1.8)
        while x<W: l=R.uniform(1.5,2.4); b.box(max(x,-W)+.0012,min(x+l,W)-.0012,y+.0012,y+w-.0012,-.02,0); x+=l
        y+=w
    b.done('floor',floor,.0012)
    # ceiling: wide panels between thin battens, with a lower band before the window
    b=Mesh(); xs=np.linspace(-W,W,6); ys=np.linspace(BACK,-1.05,9)
    for i in range(5):
        for j in range(8): b.box(xs[i]+.004,xs[i+1]-.004,ys[j]+.004,ys[j+1]-.004,H+.02,H+.04)
    b.done('ceiling',ceil,.002); b=Mesh()
    for y in ys: b.box(-W,W,y-.017,y+.017,H-.012,H+.022)
    b.done('battens',beam); b=Mesh()
    for x in xs[1:-1]: b.box(x-.017,x+.017,BACK,-1.05,H-.012,H+.022)
    by=wood('beamy',(.50,.25,.12),(.62,.35,.18),.42,'Y'); b.done('battens2',by); Mesh().box(-W,W,-1.13,-1.0,H-.20,H+.03).done('drop',beam,.006); Mesh().box(-W,W,-1.0,.10,H-.10,H-.06).done('soffit',ceil)
    # window wall
    fr=Mesh()
    for x in (-WX-.07,-1.16,1.16,WX+.07): fr.box(x-.062,x+.062,-.09,.07,0,H-.05)
    fr.done('posts',cedar,.005); b=Mesh(); b.box(-WX-.13,WX+.13,-.085,.065,Z1,Z1+.12); b.box(-W,W,-.07,.05,Z1+.12,H-.06); b.box(-WX-.13,WX+.13,-.14,.08,Z0-.07,Z0); b.done('lintel',beam,.005); Mesh().box(-WX,WX,-.03,.05,0,Z0-.07).done('under',cedar)
    sash=Mesh()
    for x0,x1 in ((-WX,-1.222),(-1.098,1.098),(1.222,WX)):
        for a,c in ((x0,x0+.028),(x1-.028,x1)): sash.box(a,c,-.012,.018,Z0,Z1)
        sash.box(x0,x1,-.012,.018,Z0,Z0+.032); sash.box(x0,x1,-.012,.018,Z1-.032,Z1)
    sash.done('sash',plain('sash',(.16,.10,.07),.4),.002)
    # side panels of cedar boards beside the window
    b=Mesh()
    for s in (-1,1):
        x=WX+.13
        while x<W: b.box(min(s*x,s*min(x+.17,W))+.0015,max(s*x,s*min(x+.17,W))-.0015,-.05,.03,0,Z1+.12); x+=.17
    b.done('sideboards',cedar,.002)
    # balcony outside
    Mesh().box(-5,5,.10,1.15,-.10,-.05).done('deck',dark); b=Mesh()
    for x in np.arange(-4.4,4.5,1.1): b.box(x-.012,x+.012,1.02,1.045,-.05,.92)
    for z in (.92,.70,.50,.30): b.box(-5,5,1.022,1.042,z-.008,z+.008)
    b.done('rail',metal,.002)
    # left wall: plaster between cedar posts. Right wall: a tatami alcove with a paper screen
    Mesh().box(-W-.1,-W,BACK,0,0,H+.1).done('lwall',wall,0); b=Mesh()
    for y in (-.06,-2.2,-4.4,-6.6,-8.8): b.box(-W,-W+.05,y-.055,y+.055,0,H)
    b.done('lposts',cedar,.004); Mesh().box(-W,-W+.03,BACK,0,0,.09).done('skirt',by)
    Mesh().box(W+1.6,W+1.7,BACK,0,0,H+.1).done('rwall',wall,0); Mesh().box(W,W+1.7,-.06,.04,0,H+.1).done('rback',wall,0); Mesh().box(-W-.1,W+1.7,BACK-.1,BACK,0,H+.1).done('bwall',plain('bw',(.55,.42,.30),.9),0); Mesh().box(W-.02,W+1.7,BACK,0,H,H+.04).done('rceil',ceil)
    b=Mesh(); [b.box(W-.06,W+.06,y-.06,y+.06,0,H) for y in (-.1,-3.1,-6.2)]; b.box(W-.05,W+.05,BACK,0,2.18,2.30); b.done('rposts',cedar,.004); b=Mesh(); b.box(W-.32,W+1.6,-3.1,-.02,0,.17); b.box(W+.02,W+1.6,-3.1,-.02,.17,.36); b.done('step',black,.006)
    tat=plain('tatami',(.52,.50,.27),.85,.15); N,L,bs=nodes(tat); wv=N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value=55; wv.bands_direction='Y'; g=N.new('ShaderNodeNewGeometry'); L.new(g.outputs['Position'],wv.inputs['Vector']); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25; bp.inputs['Distance'].default_value=.002; L.new(wv.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],bs.inputs['Normal']); Mesh().box(W+.06,W+1.58,-3.06,-.04,.36,.385).done('tatami',tat,.002)
    # paper screens glow softly from behind
    def shoji(x0,x1,y,z0,z1,nx,nz,name,axis='x'):
        k=Mesh(); t=.011
        def bar(a,b_,c,d): k.box(a,b_,y-.016,y+.016,c,d) if axis=='x' else k.box(y-.016,y+.016,a,b_,c,d)
        for i in range(nx+1): x=x0+(x1-x0)*i/nx; e=.02 if i in (0,nx) else 0; bar(x-t*.5-e*.5,x+t*.5+e*.5,z0,z1)
        for j in range(nz+1): z=z0+(z1-z0)*j/nz; e=.024 if j in (0,nz) else 0; bar(x0,x1,z-t*.5-e*.5,z+t*.5+e*.5)
        k.done(name,cedar,.0015); p=Mesh(); p.box(x0,x1,y+.004,y+.006,z0,z1) if axis=='x' else p.box(y+.004,y+.006,x0,x1,z0,z1); p.done(name+'p',paper,0)
    paper=plain('paper',(.90,.86,.76),.9,.1); N,L,b_=nodes(paper); b_.inputs['Emission Color'].default_value=(1,.86,.64,1); b_.inputs['Emission Strength'].default_value=.55
    for i in range(3): shoji(-3.0+i*.98,-3.0+(i+1)*.98-.02,W+1.56,.40,2.16,3,7,'sh%d'%i,'y')
    for i in range(4): shoji(-7.9+i*.92,-7.9+(i+1)*.92-.02,-W+.06,.06,2.1,3,8,'shl%d'%i,'y')
    # tall paper lanterns
    lamp=plain('lamp',(.95,.80,.55),.8,.1); N,L,b_=nodes(lamp); g=N.new('ShaderNodeTexCoord'); wv=N.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value=9; mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,9); L.new(g.outputs['Object'],mp.inputs[0]); L.new(mp.outputs[0],wv.inputs['Vector']); mr=N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=1.25; mr.inputs['To Max'].default_value=2.1; L.new(wv.outputs[0],mr.inputs['Value']); L.new(mr.outputs[0],b_.inputs['Emission Strength']); b_.inputs['Emission Color'].default_value=(1,.55,.19,1)
    for x,y in ((-3.42,-.38),(3.42,-.38)):
        Mesh().box(x-.125,x+.125,y-.125,y+.125,.10,1.52).done('lampp',lamp,.004); b=Mesh(); b.box(x-.15,x+.15,y-.15,y+.15,0,.03); b.box(x-.137,x+.137,y-.137,y+.137,.07,.10); b.box(x-.137,x+.137,y-.137,y+.137,1.52,1.55)
        for a in (-.131,.131):
            for c in (-.131,.131): b.box(x+a-.008,x+a+.008,y+c-.008,y+c+.008,.03,1.55)
        b.done('lampf',dark,.0015)
    # low table with a bowl and a maple branch, on the left
    Mesh().box(-2.95,-1.95,-.92,-.50,.27,.30).box(-2.88,-2.83,-.88,-.54,0,.27).box(-2.07,-2.02,-.88,-.54,0,.27).done('table',black,.005)
    clay=plain('clay',(.17,.20,.19),.35,.5); lathe('vase',[(0,0),(.075,0),(.115,.05),(.13,.12),(.10,.20),(.045,.25),(.04,.29),(.055,.31),(.045,.31),(.03,.28)],(-2.62,-.71,.30),clay)
    zab=[plain('zab%d'%i,c,.95,.1) for i,c in enumerate(((.20,.27,.30),(.50,.40,.26)))]
    for i,m in enumerate(zab):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(2.45+.02*i,-.86,.055+.105*i)); o=bpy.context.object; o.scale=(.62,.62,.10); o.rotation_euler=(0,0,.06-.16*i); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); b=o.modifiers.new('b','BEVEL'); b.width=.046; b.segments=6; o.modifiers.new('s','SUBSURF').render_levels=2; o.data.materials.append(m); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    lathe('bowl',[(0,.0),(.05,0),(.055,.012),(.10,.05),(.125,.09),(.118,.09),(.09,.05),(0,.02)],(W-.02+.5,-1.2,.385),plain('bowl',(.45,.30,.20),.4))
    # the mat, long side across the room
    mt=plain('mat',(.17,.27,.27),.9,.15); N,L,b_=nodes(mt); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=420; g=N.new('ShaderNodeNewGeometry'); L.new(g.outputs['Position'],n.inputs['Vector']); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.001; L.new(n.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b_.inputs['Normal'])
    Mesh().box(-1.0,1.0,MAT[1]-.36,MAT[1]+.36,0,.007).done('mat',mt,.003); Mesh().box(-.975,.975,MAT[1]-.335,MAT[1]-.329,.0072,.0076).box(-.975,.975,MAT[1]+.329,MAT[1]+.335,.0072,.0076).done('matline',plain('ml',(.55,.60,.52),.9),0)
MAT=(0,-2.9)
def branch():
    import garden; m=garden.mat('brleaf',(.16,.32,.05),.45,.35,.5,var=.3); bk=garden.mat('brk',(.10,.07,.05),.9); q=np.random.default_rng(5); T=[]
    for i,(a,l) in enumerate(((.45,.50),(-.55,.46),(-.1,.62),(.8,.36))):
        P=[Vector((-2.62,-.71,.585))]; d=Vector((math.sin(a),-.12+.1*i,1)).normalized()
        for k in range(9): d=(d+Vector(q.normal(0,.12,3))+Vector((math.sin(a)*.09,0,-.02))).normalized(); P.append(P[-1]+d*l/9); 
        V,F=garden.tube(P,[.006*(1-k/11) for k in range(10)],6); garden.mesh('br',V,F,bk,True); T+=[P[k]+Vector(q.normal(0,.05,3)) for k in range(3,10) for _ in range(3)]
    sp=garden.spray('brsp','maple',5,.04,.05,m,.7); garden.scatter('brat',sp,[tuple(t) for t in T],[(q.normal(0,.5),-.6+q.normal(0,.4),.8) for t in T],[q.uniform(.7,1.25) for t in T])
def light(outside=None):
    warm='autumn' in (outside or '')
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.78,.64,.48,1) if warm else (.62,.74,.55,1); b.inputs[1].default_value=1.0
    def area(n,loc,at,sx,sy,e,c,cam=False,gloss=True):
        l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=e; l.color=c; o=link(bpy.data.objects.new(n,l)); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam; o.visible_glossy=gloss; return o
    area('win',(0,.45,1.45),(0,-4,.7),5.2,2.0,250,(1,.84,.62) if warm else (.90,1.0,.80),gloss=False); area('sky',(0,1.6,3.4),(0,-2.5,0),5,2.4,160,(1,.97,.86),gloss=False)
    area('fill',(-1.5,-8.6,2.4),(0,-2.9,1),3.5,1.6,95,(1,.86,.68),gloss=False); area('cove',(0,-5.2,2.45),(0,-5.2,4),8,3,45,(1,.80,.56),gloss=False)
    for x in (-3.42,3.42): l=bpy.data.lights.new('lp','POINT'); l.energy=16; l.color=(1,.58,.25); l.shadow_soft_size=.15; o=link(bpy.data.objects.new('lp',l)); o.location=(x,-.75,.9); o.visible_glossy=False
    if outside: # the garden picture hangs outside, so the floor and the glass-smooth wood reflect it
        z=1.15; d=11.; h=2*math.tan(.42/2)*(7+d-7+7)*1.0; h=2*math.tan(.21)*(7+4); wd=h*2000/930; me=bpy.data.meshes.new('gd'); me.from_pydata([(-wd/2,4,z-h/2),(wd/2,4,z-h/2),(wd/2,4,z+h/2),(-wd/2,4,z+h/2)],[],[(0,1,2,3)]); uv=me.uv_layers.new(); [setattr(uv.data[i],'uv',u) for i,u in enumerate(((0,0),(1,0),(1,1),(0,1)))]; m=bpy.data.materials.new('gd'); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(outside); e=N.new('ShaderNodeEmission'); e.inputs[1].default_value=1.8; L.new(t.outputs[0],e.inputs[0]); L.new(e.outputs[0],N['Material Output'].inputs[0]); me.materials.append(m); o=link(bpy.data.objects.new('garden',me)); o.visible_diffuse=False; o.visible_shadow=False; return o
