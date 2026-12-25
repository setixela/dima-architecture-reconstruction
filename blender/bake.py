"""Запекание света в Cycles. blender -b web.blend --factory-startup -P blender/bake.py -- <папка> <spp> ЧАСТЬ…  части: G Gl Gv F0 F4 F6 F7 F8 F10 F11 ENV; S — только отдельным процессом (после обычных рендеров в том же запуске атлас выходит пустым)"""
import bpy,sys,json,math,time,numpy as np
from mathutils import Matrix
a=sys.argv[sys.argv.index('--')+1:]; out,spp=a[0],int(a[1]); sc=bpy.context.scene; W=json.loads(sc['web']); p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
for d in p.devices: d.use=d.type=='METAL'
sc.render.engine='CYCLES'; sc.cycles.device='GPU'; sc.cycles.samples=spp; sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=.015; sc.cycles.use_denoising=True; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.resolution_percentage=100; sc.render.use_persistent_data=True
white=bpy.data.materials.new('white'); white.use_nodes=True; nt=white.node_tree; nt.nodes.clear(); o_=nt.nodes.new('ShaderNodeOutputMaterial'); df=nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value=(1,1,1,1); nt.links.new(df.outputs[0],o_.inputs[0])
M=[o for o in sc.objects if o.type=='MESH']
def ortho(name,O,U,V,N,w,h,rx,ry,hide=()):
    """белая плоскость, видимая только камере: её яркость = освещённость/π"""
    O,U,V,N=[np.array(x,float) for x in(O,U,V,N)]; me=bpy.data.meshes.new('pl'); q=[O,O+U*w,O+U*w+V*h,O+V*h]; f=(0,1,2,3) if np.dot(np.cross(U,V),N)>0 else (3,2,1,0); me.from_pydata([x.tolist() for x in q],[],[f]); me.materials.append(white); pl=bpy.data.objects.new('pl',me); sc.collection.objects.link(pl)
    for k in('diffuse','glossy','transmission','volume_scatter','shadow'): setattr(pl,'visible_'+k,False)
    vis=[o.visible_camera for o in M]; hr=[o.hide_render for o in M]
    for o in M: o.visible_camera=False; o.hide_render=o.name in hide or o.hide_render
    d=bpy.data.cameras.new('o'); d.type='ORTHO'; d.ortho_scale=max(w,h) ; d.clip_end=5; cam=bpy.data.objects.new('o',d); sc.collection.objects.link(cam); c=O+U*w/2+V*h/2+N*1.0; R=np.eye(4); sg=1 if np.dot(np.cross(U,V),N)>0 else -1; R[:3,0]=U*sg; R[:3,1]=V; R[:3,2]=N; R[:3,3]=c; cam.matrix_world=Matrix(R.tolist()); sc.camera=cam; sc.render.resolution_x,sc.render.resolution_y=rx,ry; sc.render.filepath=f'{out}/{name}.exr'; t=time.time(); bpy.ops.render.render(write_still=True); print('BAKE',name,rx,ry,'зеркально' if sg<0 else '',round(time.time()-t,1),'c')
    for o,v,h_ in zip(M,vis,hr): o.visible_camera=v; o.hide_render=h_
    bpy.data.objects.remove(pl); bpy.data.objects.remove(cam)
for part in a[2:]:
    if part in('G','Gv','Gl'):
        g=W['ground']; w,h=g['x1']-g['x0'],g['y1']-g['y0']; rx=dict(G=4096,Gv=1024,Gl=1536)[part]
        ortho(part,(g['x0'],g['y0'],dict(G=.03,Gv=.9,Gl=.25)[part]),(1,0,0),(0,1,0),(0,0,1),w,h,rx,round(rx*h/w),hide=[o.name for o in M if o.name.startswith('V_')] if part=='Gv' else ['G_ground'] if part=='Gl' else ())
    elif part[0]=='F':
        j=part[1:]; u0,u1,px,py=W['facade'][j]; O,U,N=[np.array(x) for x in W['F'][int(j)]]; own={'0':'B_House_orange_shopfront','4':'B_House_orange_corner','6':'B_House_orange_corner_end','7':'B_Courtyard_link','8':'B_House_red_main','10':'B_House_red_wing','11':'B_House_red_wing'}[j]
        ortho(part,O+U*u0+N*.03,U,(0,0,1),N,u1-u0,28.,round((u1-u0)*W['fp']),round(28*W['fp']),hide=[own])
    elif part=='ENV':
        d=bpy.data.cameras.new('p'); d.type='PANO'; d.panorama_type='EQUIRECTANGULAR'; c=bpy.data.objects.new('p',d); sc.collection.objects.link(c); c.location=(0,0,1.7); c.rotation_euler=(math.pi/2,0,-math.pi/2); sc.camera=c; sc.render.resolution_x,sc.render.resolution_y=1024,512; sc.render.filepath=f'{out}/ENV.exr'; bpy.ops.render.render(write_still=True); print('BAKE ENV')
    elif part=='S':
        for m in bpy.data.materials: # лампочки заменены точечными источниками; случайные попадания лучей в них дают только зерно
            if m.name.startswith(('e_bulb','e_mini','e_t_','e_lamp','e_down','e_globe','glass_')) and m.node_tree:
                for n in m.node_tree.nodes:
                    if n.type=='BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value=0
                    if n.type=='EMISSION': n.inputs['Strength'].default_value=0
        o=bpy.data.objects['S_structures']; R=4096; im=bpy.data.images.new('S',R,R,float_buffer=True,alpha=True); im.colorspace_settings.name='Non-Color'
        for m in o.data.materials: n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=im; m.node_tree.nodes.active=n
        o.data.uv_layers['LM'].active=True
        for x in bpy.context.selected_objects: x.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active=o; sc.cycles.use_denoising=False; sc.cycles.use_adaptive_sampling=False; sc.cycles.sample_clamp_indirect=3; sc.cycles.sample_clamp_direct=25; b=sc.render.bake; b.use_pass_direct=b.use_pass_indirect=True; b.use_pass_color=False; b.margin=2; b.margin_type='EXTEND'; b.use_clear=True; t=time.time(); bpy.ops.object.bake(type='DIFFUSE'); im.filepath_raw=f'{out}/S.exr'; im.file_format='OPEN_EXR'; im.save(); print('BAKE S',round(time.time()-t,1),'c')
