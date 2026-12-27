# icon.py: a paper lantern at dusk, for the home screen
import cairocffi as c,math
def draw(n):
    s=c.ImageSurface(c.FORMAT_RGB24,n,n); g=c.Context(s); g.scale(n/512,n/512); p=c.LinearGradient(0,0,0,512); p.add_color_stop_rgb(0,.12,.15,.25); p.add_color_stop_rgb(1,.24,.31,.47); g.set_source(p); g.paint()
    p=c.RadialGradient(256,262,20,256,262,260); p.add_color_stop_rgba(0,1,.72,.36,.85); p.add_color_stop_rgba(.55,1,.62,.28,.28); p.add_color_stop_rgba(1,1,.6,.25,0); g.set_source(p); g.paint()
    g.rectangle(170,120,172,284); p=c.LinearGradient(170,0,342,0); p.add_color_stop_rgb(0,.96,.72,.40); p.add_color_stop_rgb(.5,1,.93,.74); p.add_color_stop_rgb(1,.96,.72,.40); g.set_source(p); g.fill()
    g.set_source_rgb(.17,.10,.07)
    for x,y,w,h in ((158,108,196,16),(158,400,196,16),(158,108,13,308),(341,108,13,308),(150,424,212,14),(250,124,7,276),(170,215,172,7),(170,308,172,7)): g.rectangle(x,y,w,h); g.fill()
    return s
for n in (180,192,512): draw(n).write_to_png(f'/home/claude/fit/public/icon-{n}.png')
