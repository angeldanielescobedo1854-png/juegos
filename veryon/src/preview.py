import bpy,sys,math,time; sys.path.insert(0,'/home/user/juegos/veryon/src')
import car
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
t=time.time(); root,wheels,M,body=car.build(); print('build',time.time()-t)
s.render.engine='CYCLES'; c=s.cycles; c.samples=24; c.use_denoising=True; c.max_bounces=5
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.05,.05,.055,1)
def area(loc,tgt,sx,sy,p):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=p; o=bpy.data.objects.new('a',l); s.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((0,0,4),(0,0,0),5,1.6,420); area((0,5,2),(0,0,.6),7,.8,260); area((0,-5,2),(0,0,.6),7,.8,260); area((6,2,2),(1,0,.5),3,.6,150); area((-6,-2,2),(-1,0,.5),3,.6,150)
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(car.simple('fl',(.06,.06,.06),0,.25))
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); s.collection.objects.link(co); s.camera=co
s.view_settings.view_transform='AgX'; s.render.resolution_x=960; s.render.resolution_y=480
V={'side':((0,-9,.9),(0,0,.6),55),'f34':((5.6,-4.2,1.5),(.2,0,.5),50),'r34':((-5.4,-4.4,1.9),(-.2,0,.5),50),'front':((8,0,.9),(0,0,.55),65),'top':((3.5,-3,5),(0,0,.4),45),'rear':((-8,0,1.1),(0,0,.6),65)}
for n in (sys.argv[1].split(',') if len(sys.argv)>1 else V):
    p,q,f=V[n]; co.location=p; co.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.lens=f
    s.render.filepath=f'/tmp/claude-0/s/545103327776/scratchpad/t/{n}.png'; t=time.time(); bpy.ops.render.render(write_still=True); print(n,time.time()-t)
