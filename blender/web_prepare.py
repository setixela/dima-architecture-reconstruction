"""Готовит веб-версию: объединяет объекты по группам освещения, прореживает ветви, раскладывает вторую развёртку (карты света).
blender -b scene.blend --factory-startup -P blender/web_prepare.py -- <выход.blend>"""
import bpy,json,sys,time,numpy as np
out=sys.argv[sys.argv.index('--')+1]; sc=bpy.context.scene; T=time.time(); F=json.loads(sc['facades']); r=np.random.default_rng(5)
GR=dict(x0=-40.,x1=50.,y0=-20.,y1=31.); FP=22.; FACE={0:(-17.4,33.6,0,0),4:(14.0,43.0,1124,0),10:(-28.5,-18.7,1764,0),8:(-32.1,36.4,0,620),11:(-47.3,-31.9,1510,620),6:(-46.3,-30.3,0,1240),7:(-30.5,-17.1,360,1240)}; FA=2048
MAP={1:0,2:0,3:0,5:4,9:8,12:11,13:10}
def geti(me,n,dt=np.int32): a=me.attributes[n]; v=np.empty(len(a.data),dt); a.data.foreach_get('value',v); return v
def co(me): v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); return v.reshape(-1,3)
def lv(me): v=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',v); return v
def pol(me): s=np.empty(len(me.polygons),np.int32); n=s.copy(); me.polygons.foreach_get('loop_start',s); me.polygons.foreach_get('loop_total',n); return s,n
def setuv(me,uv):
    l=me.uv_layers.get('LM') or me.uv_layers.new(name='LM'); l.data.foreach_set('uv',uv.astype(np.float32).ravel()); me.uv_layers.active_index=0
G={k:[] for k in 'GSBFVN'}
for o in list(sc.objects):
    if o.type!='MESH': continue
    if o.data.users>1: o.data=o.data.copy()
    o.data.transform(o.matrix_world); o.matrix_world.identity(); G[o['bake']].append(o)
# прореживание лент растительности
kept=tot=0
for o in G['V']:
    if 'rib' not in o: continue
    n,a,m,b=[int(x) for x in o['rib']]; me=o.data; P=co(me); L=lv(me).reshape(-1,4); q=.55 if o.name!='Christmas_tree_branches' else .75
    isl=np.where(L[:,0]<n*a,L[:,0]//a,n+(L[:,0]-n*a)//b); keep=r.random(n+m)<q; k=keep[isl]; tot+=len(L); kept+=k.sum(); L=L[k]; c=np.empty(len(me.loops)*4,np.float32); me.color_attributes['Col'].data.foreach_get('color',c); c=c.reshape(-1,4,4)[k]
    used,inv=np.unique(L,return_inverse=True); m2=bpy.data.meshes.new(me.name+'_w'); V=P[used]; m2.vertices.add(len(V)); m2.vertices.foreach_set('co',V.ravel()); m2.loops.add(L.size); m2.loops.foreach_set('vertex_index',inv.astype(np.int32).ravel()); m2.polygons.add(len(L)); m2.polygons.foreach_set('loop_start',np.arange(0,L.size,4,dtype=np.int32)); m2.polygons.foreach_set('use_smooth',np.ones(len(L),bool)); m2.materials.append(me.materials[0]); m2.uv_layers.new(name='UVMap'); m2.color_attributes.new('Col','FLOAT_COLOR','CORNER').data.foreach_set('color',c.ravel()); m2.update(); m2.validate(); o.data=m2
print('ленты',tot,'->',kept)
for g in 'GV': # плоская проекция сверху
    for o in G[g]: me=o.data; q=co(me)[lv(me)]; setuv(me,np.c_[(q[:,0]-GR['x0'])/(GR['x1']-GR['x0']),(q[:,1]-GR['y0'])/(GR['y1']-GR['y0'])].clip(0,1))
for o in G['B']:
    me=o.data; f=geti(me,'fid'); s,n=pol(me); q=co(me)[lv(me)]; lf=np.repeat(f,n); uv=np.zeros((len(q),2)); base=next((MAP.get(int(x),int(x)) for x in f if MAP.get(int(x),int(x)) in FACE),0)
    for i in np.unique(lf):
        j=MAP.get(int(i),int(i)); j=j if j in FACE else base; k=lf==i; u0,u1,px,py=FACE[j]; O,U,_=[np.array(a) for a in F[j]]; u=((q[k]-O)@U).clip(u0+.06,u1-.06); z=q[k][:,2].clip(.05,27.9); uv[k]=np.c_[(px+(u-u0)*FP)/FA,(py+z*FP)/FA]
    setuv(me,uv)
# атлас для навеса, перголы, мебели, фонарей
W=4096; ch=[];off=0; parts=[]
for o in G['S']:
    me=o.data; c=geti(me,'chart'); s,n=pol(me); u=np.empty(len(me.loops)*2,np.float32); me.uv_layers['LM'].data.foreach_get('uv',u); u=u.reshape(-1,2); lc=np.repeat(c,n)+off; P=co(me); d=np.hypot(*P[:,:2].mean(0)); sc_=1. if d<13 else .55 if d<22 else .3
    if o.name.startswith('Lamp'): sc_=.35
    if o.name in('Canopy_roof_edge','Pergola_roof'): sc_=.45
    parts.append((o,lc,u*sc_)); off+=int(c.max())+1
LC=np.concatenate([p[1] for p in parts]); U=np.concatenate([p[2] for p in parts]); mn=np.full((off,2),1e9); mx=-mn; np.minimum.at(mn,LC,U); np.maximum.at(mx,LC,U); sz=np.maximum(mx-mn,0); used=np.isfinite(sz).all(1)&(mn[:,0]<1e8); sz[~used]=0
rot=sz[:,1]>sz[:,0]; w=np.where(rot,sz[:,1],sz[:,0]); h=np.where(rot,sz[:,0],sz[:,1]); order=np.lexsort((-w,-h)); order=order[used[order]]; PAD=2
def pack(D):
    x=y=0; sh=0; X=np.zeros(off);Y=np.zeros(off); wi=np.ceil(w*D)+1+PAD; hi=np.ceil(h*D)+1+PAD
    for i in order:
        a=wi[i]
        if a>W: return None
        if x+a>W: y+=sh; x=0; sh=0
        if y+hi[i]>W: return None
        X[i]=x;Y[i]=y; x+=a; sh=max(sh,hi[i])
    return X,Y
lo,hi=5.,200.
for _ in range(11):
    m=(lo+hi)/2; lo,hi=(m,hi) if pack(m) else (lo,m)
X,Y=pack(lo); print('атлас S: плотность',round(lo,1),'пикс/м, развёрток',int(used.sum()))
q=(U-mn[LC]); q=np.where(rot[LC][:,None],q[:,::-1],q)*lo; uv=np.c_[(X[LC]+1.0+q[:,0])/W,(Y[LC]+1.0+q[:,1])/W]; i=0; np.savez(out.replace('.blend','_charts.npz'),x=X,y=Y,w=np.ceil(w*lo)+1+PAD,h=np.ceil(h*lo)+1+PAD,used=used,W=W)
for o,lc,_ in parts: setuv(o.data,uv[i:i+len(lc)]); i+=len(lc)
# объединение
def join(objs,name):
    if not objs: return
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    if len(objs)>1: bpy.ops.object.join()
    objs[0].name=name; objs[0].data.name=name
pav=[o for o in G['G'] if o.name.startswith('Pavers')]
for i,o in enumerate(pav): o.name=f'G_pavers_{i:02d}'
join([o for o in G['G'] if o not in pav],'G_ground'); join(G['S'],'S_structures')
for o in G['B']: o['src']=o.name; o.name='B_'+o.name
join(G['F'],'F_far'); 
cx=lambda o:co(o.data)[:,0].mean(); V=[o for o in G['V']]; tree=[o for o in V if o.name.startswith('Christmas')]; rest=[o for o in V if o not in tree]; sets=[(nm,[o for o in rest if a<=cx(o)<b]) for nm,a,b in(('W',-99,-8),('C',-8,16),('E',16,99))]; join(tree,'V_tree')
for nm,x in sets: join(x,'V_'+nm)
join(G['N'],'N_lights')
sc['web']=json.dumps(dict(ground=GR,facade=FACE,fp=FP,fa=FA,F=F)); bpy.ops.wm.save_as_mainfile(filepath=out,compress=False); print('готово',round(time.time()-T,1),[ (o.name,len(o.data.polygons)) for o in sc.objects if o.type=='MESH' and not o.name.startswith('G_pav')])
