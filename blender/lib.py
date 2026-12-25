"""Мини-библиотека построения сеток: накопление граней в numpy -> редактируемые объекты Blender."""
import bpy, math, os, numpy as np
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..')); TEX=os.path.join(ROOT,'textures')
rng=np.random.default_rng(2412)
# материал: (набор текстур | None, тон sRGB-линейный, множитель шероховатости, металл, излучение, размер тайла в метрах (U,V))
MATS={
 'wood_seat':('wood',(.50,.465,.41),.8,0,0,(1.2,.6)), 'wood_canopy':('wood',(.245,.235,.215),1.,0,0,(1.2,.6)), 'wood_fascia':('wood',(.25,.232,.205),1.,0,0,(1.2,.6)),
 'wood_lattice':('wood',(.43,.38,.325),1.,0,0,(1.2,.6)), 'wood_bench':('wood',(.42,.388,.345),.85,0,0,(1.2,.6)),
 'wood_table':('wood',(.47,.40,.325),.62,0,0,(1.2,.6)), 'wood_ceiling':('wood',(.23,.18,.135),.9,0,0,(1.2,.6)),
 'wood_pergola':('wood',(.23,.19,.158),.9,0,0,(1.2,.6)), 'wood_swing':('wood',(.44,.30,.205),.8,0,0,(1.2,.6)),
 'wood_light':('wood',(.62,.56,.48),.8,0,0,(1.2,.6)), 'wood_dark':('wood',(.06,.05,.045),.9,0,0,(1.2,.6)),
 'brick_orange':('brick_orange',(1,1,1),1,0,0,(1.04,1.04)), 'brick_dull':('brick_orange',(.62,.64,.70),1,0,0,(1.04,1.04)),
 'brick_red':('brick_red',(.66,.80,.86),1,0,0,(1.04,1.04)), 'brick_dark':('brick_dark',(1.,.97,.93),.9,0,0,(1.25,1.0)),
 'panel_beige':('concrete',(.62,.54,.44),1,0,0,(3,3)), 'panel_grey':('concrete',(.27,.245,.225),1,0,0,(3,3)),
 'plaster_white':('concrete',(.80,.74,.62),1,0,0,(3,3)), 'plaster_far':('concrete',(.56,.515,.45),1,0,.012,(6,6)), 'plaster_brown':('concrete',(.25,.19,.155),1,0,0,(6,6)),
 'concrete':('concrete',(.56,.53,.48),1,0,0,(2,2)), 'concrete_lid':('concrete',(.80,.76,.70),.55,0,0,(2,2)), 'concrete_side':('concrete',(.30,.285,.26),1,0,0,(2,2)),
 'stone_top':('wood',(.62,.58,.52),.42,0,0,(2.4,1.2)), 'tile':('concrete',(.66,.60,.51),.42,0,0,(1.7,1.7)), 'joint':('concrete',(.055,.048,.04),1,0,0,(1,1)),
 'paver':('paver',(1,1,1),1,0,0,(.64,.64)), 'paving_far':('paving_far',(1,1,1),1,0,0,(64*.106,64*.106)),
 'asphalt':('asphalt',(.30,.30,.295),.85,0,0,(2.2,2.2)), 'road':('asphalt',(.10,.10,.105),.7,0,0,(2.2,2.2)), 'grass':('grass',(.17,.165,.12),1,0,0,(1.6,1.6)), 'soil':('asphalt',(.055,.045,.035),1.2,0,0,(1.3,1.3)),
 'metal_dark':('powder',(.055,.056,.058),.9,.0,0,(1,1)), 'metal_grey':('powder',(.33,.335,.33),.8,.0,0,(1,1)), 'metal_grate':('powder',(.16,.155,.145),.7,.6,0,(1,1)), 'pipe':('powder',(.25,.17,.115),1,0,0,(1,1)), 'metal_steel':('powder',(.34,.34,.335),.7,.85,0,(1,1)),
 'frame_dark':('powder',(.035,.035,.037),.8,0,0,(1,1)), 'frame_white':('powder',(.75,.73,.68),.8,0,0,(1,1)), 'white_paint':('powder',(.82,.81,.77),.9,0,0,(1,1)),
 'glass_dark':(None,(.018,.021,.026),.09,0,0,(1,1)), 'glass_curtain':('curtain',(.62,.57,.47),.16,0,.022,(2.3,1.7)), 'glass_blind':(None,(.42,.39,.33),.18,0,.008,(1,1)), 'spandrel':(None,(.045,.045,.05),.42,0,0,(1,1)),
 'cable':(None,(.02,.02,.02),.6,0,0,(1,1)), 'rope':(None,(.62,.58,.5),.9,0,0,(1,1)), 'car_paint':(None,(.60,.62,.64),.28,.2,0,(1,1)), 'car_dark':(None,(.02,.022,.03),.25,.1,0,(1,1)), 'rubber':(None,(.015,.015,.015),.8,0,0,(1,1)),
 'twig':(None,(1,1,1),.9,0,0,(1,1)), 'needle':(None,(1,1,1),.75,0,0,(1,1)), 'bark':('wood',(.12,.095,.075),1.2,0,0,(.5,.25)),
 'rules':('sign_rules',(1,1,1),.6,0,.05,(1,1)), 'gifts':('print_gifts',(1,1,1),.45,0,.32,(1,1)),
}
def E(name,col,strength,tex=None): MATS[name]=(tex,col,.5,0,strength,(1,1))
E('e_bulb',(1,.77,.45),34); E('e_mini',(1,.80,.52),10); E('e_lamp',(1,.86,.66),60); E('e_lampcool',(.80,.92,1),60); E('e_down',(1,.88,.68),30); E('e_globe',(.93,.97,1),42); E('e_panel',(.98,1,.98),16)
E('e_win',(1,.84,.60),.15,'curtain'); E('e_wincool',(.93,.98,.92),2.4); E('e_shop',(.9,.93,1),.55,'screen_shop'); E('e_white',(.9,.96,1),7); E('e_green',(.05,1,.32),7); E('e_magenta',(1,1,1),3,'screen_magenta'); E('e_blue',(1,1,1),1.6,'screen_blue'); E('e_bluewin',(.10,.28,1),.55,'curtain'); E('e_warm',(1,.70,.42),3); E('e_lobby',(.94,.97,.93),2.3); E('e_star',(1,.16,.26),13); E('e_starcore',(1,.80,.82),16)
for n,c in dict(red=(1,.06,.05),green=(.10,1,.35),blue=(.06,.13,1),white=(1,.86,.70),cyan=(.25,.85,1),pink=(1,.25,.5),amber=(1,.45,.10)).items(): E('e_t_'+n,c,4.5)
E('sign_market',(1,1,1),5,'sign_market'); E('sign_atelier',(1,1,1),1.2,'sign_atelier'); E('sign_veg',(1,1,1),4,'sign_veg'); E('sign_meat',(1,1,1),7,'sign_meat')
def tile(m): return MATS[m][5]
_m={}
def image(name,data=False):
    im=bpy.data.images.get(name+'.png') or bpy.data.images.load(f'{TEX}/{name}.png')
    im.colorspace_settings.name='Non-Color' if data else 'sRGB'; return im
def material(name):
    if name in _m: return _m[name]
    tex,tint,rf,metal,em,_=MATS[name]; m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; N,L=nt.nodes,nt.links; b=N['Principled BSDF']; m.use_backface_culling=False
    b.inputs['Roughness'].default_value=min(1,rf); b.inputs['Metallic'].default_value=metal; b.inputs['Base Color'].default_value=(*tint,1)
    vc=name in('paver','twig','needle','tile')
    def mul(a,c,isattr=False):
        x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1
        L.new(a,x.inputs[6]); 
        if isattr: L.new(c,x.inputs[7])
        else: x.inputs[7].default_value=c
        return x.outputs[2]
    if vc: at=N.new('ShaderNodeVertexColor'); at.layer_name='Col'
    single=tex and (tex.startswith(('sign_','print_','screen_')) or (em and tex=='curtain') or tex=='curtain')
    if tex:
        t=N.new('ShaderNodeTexImage'); t.image=image(tex if (single and tex!='curtain') else tex+'_albedo'); out=t.outputs[0]
        if tuple(tint)!=(1,1,1): out=mul(out,(*tint,1))
        if vc: out=mul(out,at.outputs[0],True)
        if em: L.new(out,b.inputs['Emission Color'])
        L.new(out,b.inputs['Base Color'])
        if not single:
            n=N.new('ShaderNodeTexImage'); n.image=image(tex+'_normal',True); nm=N.new('ShaderNodeNormalMap'); nm.inputs[0].default_value=1.; L.new(n.outputs[0],nm.inputs[1]); L.new(nm.outputs[0],b.inputs['Normal'])
            o=N.new('ShaderNodeTexImage'); o.image=image(tex+'_orm',True); sp=N.new('ShaderNodeSeparateColor'); L.new(o.outputs[0],sp.inputs[0])
            mt=N.new('ShaderNodeMath'); mt.operation='MULTIPLY'; mt.inputs[1].default_value=rf; L.new(sp.outputs[1],mt.inputs[0]); L.new(mt.outputs[0],b.inputs['Roughness'])
    elif vc: L.new(at.outputs[0],b.inputs['Base Color'])
    if em:
        if not tex: b.inputs['Emission Color'].default_value=(*tint,1); b.inputs['Base Color'].default_value=(*[c*.6 for c in tint],1)
        b.inputs['Emission Strength'].default_value=em
        if name.startswith(('e_bulb','e_mini','e_t_','e_lamp','e_down','e_globe','glass_')): m.cycles.emission_sampling='NONE' # свет от них даёт точечный источник
    _m[name]=m; return m
def coll(name,parent=None):
    c=bpy.data.collections.get(name)
    if not c: c=bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c
def rotz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
I3=np.eye(3)
class MB:
    def __init__(s): s.v=[]; s.f=[]; s.uv=[]; s.m=[]; s.c=[]; s.names=[]; s.n=0; s.sm=[]; s.ch=[]; s.lm=[]; s.fid=[]; s.nch=0; s.cur=-1 # ch/lm — развёртка карты света в метрах, fid — номер фасада
    def mi(s,m):
        if m not in s.names: s.names.append(m)
        return s.names.index(m)
    def chart(s,pts):
        n=np.cross(pts[1]-pts[0],pts[2]-pts[0]); n/=np.linalg.norm(n)+1e-12; e=np.roll(pts,-1,0)-pts; a=e[np.argmax((e**2).sum(1))]; a=a/(np.linalg.norm(a)+1e-12); s.nch+=1; return (s.nch-1,a,np.cross(n,a))
    def poly(s,pts,mat,uv=None,col=(1,1,1),smooth=False,chart=None):
        pts=np.asarray(pts,float); k=len(pts); c_=chart or s.chart(pts); s.ch.append(c_[0]); s.lm+= [tuple(q) for q in np.c_[pts@c_[1],pts@c_[2]]]; s.fid.append(s.cur); s.last=c_; s.v.append(pts); s.f.append(tuple(range(s.n,s.n+k))); s.n+=k; s.m.append(s.mi(mat)); s.sm.append(smooth); s.c+= [col]*k
        if uv is None:
            n=np.cross(pts[1]-pts[0],pts[2]-pts[0]); n/=np.linalg.norm(n)+1e-12; tu,tv=tile(mat)
            if abs(n[2])>.7: a,b=np.array([1,0,0.]),np.array([0,1.,0])
            else: a=np.array([-n[1],n[0],0]); a/=np.linalg.norm(a); b=np.array([0,0,1.])
            uv=np.c_[pts@a/tu,pts@b/tv]
        s.uv+= [tuple(q) for q in uv]
    def mesh(s,V,F,mat,UV=None,col=(1,1,1),smooth=False):
        """V вершины, F список граней, UV на вершину"""
        V=np.asarray(V,float); s.v.append(V); mi=s.mi(mat); tu,tv=tile(mat); s.nch+=1; cc=V.mean(0); Q=np.asarray(UV)*[tu,tv] if UV is not None else np.c_[V[:,0]-cc[0],V[:,1]-cc[1]+(V[:,2]-cc[2])*.7]
        for f in F:
            s.ch.append(s.nch-1); s.fid.append(s.cur); s.lm+=[tuple(Q[i]) for i in f]
            s.f.append(tuple(int(i)+s.n for i in f)); s.m.append(mi); s.sm.append(smooth); s.c+= [col]*len(f); s.uv+=[tuple(UV[i]) for i in f] if UV is not None else [(0,0)]*len(f)
        s.n+=len(V)
    def box(s,c,size,mat,R=I3,bevel=0,col=(1,1,1),skip=()):
        c=np.asarray(c,float); h=np.asarray(size,float)/2; tu,tv=tile(mat); long=int(np.argmax(h)); off=rng.random(2)*5
        def P(q): return c+np.asarray(q)@R.T
        def uvf(q,ax):
            o=[a for a in(0,1,2) if a!=ax]; 
            if long in o: u,v=long,[a for a in o if a!=long][0]
            else: u,v=o
            return [(p[u]/tu+off[0],p[v]/tv+off[1]+ax*.37) for p in q]
        b=min(bevel,h.min()*.9); par={}
        for ax in range(3):
            for sg in(-1,1):
                if (ax,sg) in skip: continue
                a1,a2=(ax+1)%3,(ax+2)%3; q=[]
                for i,j in((-1,-1),(1,-1),(1,1),(-1,1)):
                    p=np.zeros(3); p[ax]=sg*h[ax]; p[a1]=i*(h[a1]-b); p[a2]=j*(h[a2]-b); q.append(p)
                if sg<0: q=q[::-1]
                s.poly([P(p) for p in q],mat,uvf(q,ax),col); par[ax,sg]=s.last
        if b>0:
            for ax in range(3): # 12 фасок
                a1,a2=(ax+1)%3,(ax+2)%3
                for i in(-1,1):
                    for j in(-1,1):
                        q=[]
                        for t,k in((-1,0),(1,0),(1,1),(-1,1)):
                            p=np.zeros(3); p[ax]=t*(h[ax]-b); p[a1]=i*(h[a1]-(b if k else 0)); p[a2]=j*(h[a2]-(0 if k else b)); q.append(p)
                        out=np.zeros(3); out[a1]=i; out[a2]=j
                        if np.dot(np.cross(q[1]-q[0],q[2]-q[0]),out)<0: q=q[::-1]
                        s.poly([P(p) for p in q],mat,uvf(q,a1),col,chart=par.get((a1,i)))
            for i in(-1,1):
                for j in(-1,1):
                    for k in(-1,1):
                        sg=np.array([i,j,k]); q=[]
                        for a in range(3): p=sg*(h-b); p[a]=sg[a]*h[a]; q.append(p)
                        if np.dot(np.cross(q[1]-q[0],q[2]-q[0]),sg)<0: q=q[::-1]
                        s.poly([P(p) for p in q],mat,uvf(q,2),col,chart=par.get((2,k)))
    def extrude(s,pts2,O,U,W,N,t,mat,ang=0.,col=(1,1,1)):
        """плоский многоугольник pts2 (u,w) в базисе U,W; толщина t вдоль N; ang — направление волокна"""
        pts2=np.asarray(pts2,float); 
        if len(pts2)<3: return
        ar=.5*np.sum(pts2[:,0]*np.roll(pts2[:,1],-1)-np.roll(pts2[:,0],-1)*pts2[:,1])
        if abs(ar)<1e-5: return
        if ar<0: pts2=pts2[::-1]
        O,U,W,N=[np.asarray(a,float) for a in(O,U,W,N)]; 
        if np.dot(np.cross(U,W),N)*t<0: pts2=pts2[::-1]
        tu,tv=tile(mat); ca,sa=math.cos(ang),math.sin(ang); off=rng.random(2)*5; uv=np.c_[(pts2[:,0]*ca+pts2[:,1]*sa)/tu+off[0],(-pts2[:,0]*sa+pts2[:,1]*ca)/tv+off[1]]
        A=O+pts2[:,:1]*U+pts2[:,1:]*W; B=A+N*t; k=len(A)
        s.poly(B,mat,uv,col); s.poly(A[::-1],mat,uv[::-1],col)
        for i in range(k):
            j=(i+1)%k; s.poly([A[i],A[j],B[j],B[i]],mat,[uv[i],uv[j],uv[j]+[0,t/tv],uv[i]+[0,t/tv]],col)
    def tube(s,P,r,mat,n=8,cap=True,col=(1,1,1)):
        P=np.asarray(P,float); r=np.broadcast_to(r,(len(P),)); tu,tv=tile(mat); V=[];UV=[];F=[]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; ref=None
        for i,p in enumerate(P):
            t=P[min(i+1,len(P)-1)]-P[max(i-1,0)]; t/=np.linalg.norm(t)+1e-12
            if ref is None: ref=np.cross(t,[0,0,1.] if abs(t[2])<.9 else [1.,0,0])
            a=ref-t*np.dot(ref,t); a/=np.linalg.norm(a)+1e-12; ref=a; b=np.cross(t,a)
            for k in range(n+1): th=2*np.pi*k/n; V.append(p+r[i]*(a*math.cos(th)+b*math.sin(th))); UV.append((L[i]/tu,k/n*2*np.pi*r[i]/tv))
        for i in range(len(P)-1):
            for k in range(n): q=i*(n+1)+k; F.append((q,q+1,q+n+2,q+n+1))
        s.mesh(V,F,mat,UV,col,True)
        if cap:
            for i,rev in((0,True),(len(P)-1,False)):
                q=V[i*(n+1):i*(n+1)+n]; s.poly(q[::-1] if rev else q,mat,None,col)
    def sphere(s,c,r,mat,n=8,m=5,sz=1.,col=(1,1,1)):
        c=np.asarray(c,float); V=[c+[0,0,r*sz]]; F=[]
        for i in range(1,m):
            a=np.pi*i/m
            for k in range(n): b=2*np.pi*k/n; V.append(c+[r*math.sin(a)*math.cos(b),r*math.sin(a)*math.sin(b),r*sz*math.cos(a)])
        V.append(c-[0,0,r*sz]); e=len(V)-1
        for k in range(n): F.append((0,1+k,1+(k+1)%n)); F.append((e,e-n+(k+1)%n,e-n+k))
        for i in range(m-2):
            for k in range(n): a=1+i*n+k; b=1+i*n+(k+1)%n; F.append((a,a+n,b+n,b))
        s.mesh(V,F,mat,None,col,True)
    def cyl(s,c,r,h,mat,n=16,axis=2):
        P=np.array([c,c],float); P[0][axis]-=h/2; P[1][axis]+=h/2; s.tube(P,r,mat,n)
    def build(s,name,co,bake='S',loc=(0,0,0),rot=0,props=None):
        me=bpy.data.meshes.new(name); V=np.concatenate(s.v) if s.v else np.zeros((0,3)); me.from_pydata(V.tolist(),[],s.f)
        for n in s.names: me.materials.append(material(n))
        me.polygons.foreach_set('material_index',np.array(s.m,np.int32)); me.polygons.foreach_set('use_smooth',np.array(s.sm,bool))
        uv=me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',np.array(s.uv,np.float32).ravel())
        L_=me.uv_layers.new(name='LM'); L_.data.foreach_set('uv',np.array(s.lm,np.float32).ravel()); me.uv_layers.active_index=0; me.uv_layers['UVMap'].active_render=True
        for nm,dt in(('chart',s.ch),('fid',s.fid)): a=me.attributes.new(nm,'INT','FACE'); a.data.foreach_set('value',np.array(dt,np.int32))
        if any(n in('paver','twig','needle','tile') for n in s.names):
            c=np.array(s.c,np.float32); a=me.color_attributes.new('Col','FLOAT_COLOR','CORNER'); a.data.foreach_set('color',np.c_[c,np.ones(len(c),np.float32)].ravel())
        me.update(); return place(me,name,co,bake,loc,rot,props)
def place(me,name,co,bake='S',loc=(0,0,0),rot=0,props=None):
    o=bpy.data.objects.new(name,me); co.objects.link(o); o.location=loc; o.rotation_euler[2]=rot; o['bake']=bake
    for k,v in (props or {}).items(): o[k]=v
    return o
def clip(poly,axis,val,keep_less):
    out=[]; P=[np.asarray(p,float) for p in poly]
    for i in range(len(P)):
        a,b=P[i],P[(i+1)%len(P)]; ia=(a[axis]<=val)==keep_less or a[axis]==val; ib=(b[axis]<=val)==keep_less or b[axis]==val
        if ia: out.append(a)
        if ia!=ib: t=(val-a[axis])/(b[axis]-a[axis]); out.append(a+(b-a)*t)
    return out
def clip_rect(p,u0,u1,w0,w1):
    for ax,v,l in((0,u0,False),(0,u1,True),(1,w0,False),(1,w1,True)):
        if len(p)<3: return []
        p=clip(p,ax,v,l)
    return p
def light(kind,name,loc,power,color,size=.1,aim=None,spot=None,sizey=None,co=None):
    d=bpy.data.lights.new(name,kind); d.energy=power; d.color=color
    if kind in('POINT','SPOT'): d.shadow_soft_size=size
    if kind=='SPOT': d.spot_size=math.radians(spot or 120); d.spot_blend=.6
    if kind=='AREA':
        d.size=size
        if sizey: d.shape='RECTANGLE'; d.size_y=sizey
    o=bpy.data.objects.new(name,d); (co or coll('20_Lights')).objects.link(o); o.location=loc
    if aim is not None:
        from mathutils import Vector
        o.rotation_euler=Vector(aim).to_track_quat('-Z','Y').to_euler()
    return o
