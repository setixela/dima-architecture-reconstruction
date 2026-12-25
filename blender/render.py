"""blender -b scene.blend -P blender/render.py -- <папка> <spp> <ширина> <экспозиция> КАМЕРА [КАМЕРА…]  — сохраняет EXR"""
import bpy,sys,time,math
a=sys.argv[sys.argv.index('--')+1:]; out,spp,W,ex=a[0],int(a[1]),int(a[2]),float(a[3]); sc=bpy.context.scene
p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
for d in p.devices: d.use=d.type=='METAL'
sc.cycles.device='GPU'; sc.cycles.samples=spp; sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=.02; sc.render.resolution_percentage=100; sc.render.use_persistent_data=True
sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'
for c in a[4:]:
    if c.startswith('PANO'):
        d=bpy.data.cameras.new('p'); d.type='PANO'; d.panorama_type='EQUIRECTANGULAR'; o=bpy.data.objects.new('p',d); sc.collection.objects.link(o); o.location=(0,0,1.56); d.latitude_min=math.radians(-26); d.latitude_max=math.radians(24)
        o.rotation_euler=(math.pi/2,0,math.radians(56.8-180-90)) ; sc.camera=o; sc.render.resolution_x=W; sc.render.resolution_y=int(W*50/360)
    else: sc.camera=bpy.data.objects[c]; sc.render.resolution_x=W; sc.render.resolution_y=int(round(W*9/16))
    t=time.time(); sc.render.filepath=f'{out}/{c}.exr'; bpy.ops.render.render(write_still=True); print('RENDER',c,round(time.time()-t,1),'c')
