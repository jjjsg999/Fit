import sys; sys.path.insert(0,'/home/claude/work/human'); import build,styles,people,copy,time
for n in sys.argv[1:] or ('woman','man'):
    t=time.time(); P=copy.deepcopy(getattr(people,n.upper())); S=getattr(styles,n.upper()); P['extra']['expression/units/%s/mouth-corner-puller'%S['race']]=.42 if n=='woman' else .34
    for q in ('left','right'): P['extra']['expression/units/asian/eye-%s-slit'%q]=.12 if n=='woman' else .06
    r=build.make(P,S); build.write('/home/claude/work/human/'+n,*r); print(time.time()-t)
