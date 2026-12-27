import sys,time; sys.path.insert(0,'/home/claude/work/room'); import bpy,garden
season=sys.argv[1]; W,H,S=map(int,sys.argv[2:5]); out=sys.argv[5]
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=S; s.cycles.use_denoising=True; s.cycles.max_bounces=6; s.cycles.transparent_max_bounces=8; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=.45
garden.build(season); garden.light(); c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera=c; c.location=(0,-7,1.15); c.rotation_euler=(1.5708,0,0); c.data.sensor_fit='VERTICAL'; c.data.angle=.42
c.data.dof.use_dof=True; c.data.dof.focus_distance=10.6; c.data.dof.aperture_fstop=1.4
s.render.resolution_x,s.render.resolution_y=W,H; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_depth='16'; s.render.filepath=out; t=time.time(); bpy.ops.render.render(write_still=True); print('took',time.time()-t)
