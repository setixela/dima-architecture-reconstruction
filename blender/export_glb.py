"""blender -b web.blend --factory-startup -P blender/export_glb.py -- <raw.glb>"""
import bpy,sys
out=sys.argv[sys.argv.index('--')+1]
for o in bpy.context.scene.objects:
    o.select_set(o.type=='MESH')
    if o.type=='MESH':
        for n in('fid','chart'):
            a=o.data.attributes.get(n)
            if a: o.data.attributes.remove(a)
        for k in list(o.keys()): del o[k]
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=True,export_yup=True,export_lights=False,export_cameras=False,export_apply=False,export_normals=True,export_tangents=False,export_texcoords=True,export_vertex_color='MATERIAL',export_extras=False,export_animations=False,export_image_format='AUTO',export_materials='EXPORT')
import re,json; sys.path.insert(0,__file__.rsplit('/',1)[0]); import lib
json.dump({k:dict(tex=v[0],tint=v[1],rough=v[2],metal=v[3],emit=v[4]) for k,v in lib.MATS.items()},open(out.replace('.glb','.materials.json'),'w'))
