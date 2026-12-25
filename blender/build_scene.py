"""Сборка сцены. Система координат: X — вдоль аллеи, Y — к оранжевому дому с перголой, Z — вверх, метры.
Начало координат — точка съёмки на земле; высота камеры 1,56 м. Размеры сняты с калиброванной панорамы (см. docs/measurements.md)."""
import bpy, sys, os, math, json, time, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
T0=time.time(); H=1.56; TH=56.8
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
INF={'evidence':'inferred'}; OBS={'evidence':'observed'}
C={k:coll(k) for k in ['01_Paving','02_Fountain','03_Canopy','04_Pergola','05_Furniture','06_Vegetation','07_Buildings_Near','08_Buildings_Far','09_Lamps','10_Garlands','11_ChristmasTree','12_Signs','13_Street','20_Lights','21_Cameras','99_Inferred']}
def pol(az,d,z=0): a=math.radians(az-TH); return np.array([d*math.cos(a),-d*math.sin(a),z])
def at_el(az,d,el): p=pol(az,d); p[2]=H+d*math.tan(math.radians(el)); return p
def inpoly(x,y,P):
    r=np.zeros(np.shape(x),bool); n=len(P)
    for i in range(n):
        (x0,y0),(x1,y1)=P[i],P[(i+1)%n]
        with np.errstate(divide='ignore',invalid='ignore'): r^=((y0>y)!=(y1>y))&(x<(x1-x0)*(y-y0)/(y1-y0)+x0)
    return r
# ───────────────────────── 01 мощение
SQUARE=[(-34.8,8.6),(-15.6,7.3),(-11.4,9.0),(-9.9,9.35),(-3.0,9.35),(-2.55,10.6),(-1.7,14.4),(15.2,14.4),(15.6,12.5),(17.9,9.4),(18.3,4.6),(21.5,3.3),(24.0,2.9),(46,3.1),(46,-5.6),(34,-6.0),(21.4,-6.6),(20.6,-8.75),(-9.2,-8.75),(-10.5,-15.6),(-16.5,-16.7),(-20.5,-12.7),(-23.6,-11.0),(-29.4,-9.3),(-34.8,-8.5)]
FX0,FX1,FY0,FY1=-6.45,8.29,-2.08,2.02
HATCH=[(8.55,-1.31,9.33,-.62),(10.55,2.08,11.25,2.74)]
def pavers():
    PU=.106; r=np.random.default_rng(1); near=[];X0,X1,Y0,Y1=-35,46,-17,14.4; rows=[]
    for c in range(int((X1-X0)/PU)):
        s=0; n=int((Y1-Y0)/PU); 
        L=r.choice([1,2,3],size=n,p=[.44,.40,.16]); st=np.cumsum(np.r_[-r.integers(0,3),L]); k=st[:-1]<n
        rows.append(np.c_[np.full(k.sum(),c),st[:-1][k],L[k]])
    R=np.concatenate(rows).astype(float); x0=X0+R[:,0]*PU; y0=Y0+R[:,1]*PU; ln=R[:,2]*PU; cx=x0+PU/2; cy=y0+ln/2
    ok=inpoly(cx,cy,SQUARE)&~((cx>FX0-.02)&(cx<FX1+.02)&(y0+ln>FY0+.02)&(y0<FY1-.02))
    for a,b,c_,d in HATCH: ok&=~((cx>a-.04)&(cx<c_+.04)&(y0+ln>b)&(y0<d))
    x0,y0,ln,cx,cy,U=x0[ok],y0[ok],ln[ok],cx[ok],cy[ok],R[ok,2]
    dark=r.random(len(x0))<np.choose(U.astype(int)-1,[.44,.30,.10])
    base=np.where(dark[:,None],[.046,.041,.037],[.50,.475,.43])*r.normal(1,.10,(len(x0),1))*(1+r.normal(0,.02,(len(x0),3)))
    print('брусчатка, шт.:',len(x0)); 
    chunk=(np.floor((x0+36)/14)*10+np.floor((y0+18)/12)).astype(int)
    for ch in np.unique(chunk):
        k=np.where(chunk==ch)[0]; n=len(k); g=.0032; b=.0085
        a0=x0[k]+g;a1=x0[k]+PU-g;b0=y0[k]+g;b1=y0[k]+ln[k]-g; z=r.normal(0,.0016,n); tx=r.normal(0,.006,n); ty=r.normal(0,.005,n)
        def V(x,y,dz): return np.stack([x,y,z+dz+(x-cx[k])*tx+(y-cy[k])*ty],1)
        q=[V(a0+b,b0+b,0),V(a1-b,b0+b,0),V(a1-b,b1-b,0),V(a0+b,b1-b,0),V(a0,b0,-.014),V(a1,b0,-.014),V(a1,b1,-.014),V(a0,b1,-.014)]
        P=np.stack(q,1).reshape(-1,3); F=np.array([[0,1,2,3],[4,5,1,0],[5,6,2,1],[6,7,3,2],[7,4,0,3]]); F=(F[None]+np.arange(n)[:,None,None]*8).reshape(-1,4)
        me=bpy.data.meshes.new(f'Pavers_{ch}'); me.vertices.add(len(P)); me.vertices.foreach_set('co',P.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
        me.materials.append(material('paver')); uv=me.uv_layers.new(name='UVMap'); j=r.random((n,2))*4; UV=(P[:,:2]/.64+np.repeat(j,8,0))[F.ravel()]; uv.data.foreach_set('uv',UV.astype(np.float32).ravel())
        cc=np.repeat(base[k],8,0)*np.tile([1,1,1,1,.62,.62,.62,.62],n)[:,None]; at=me.color_attributes.new('Col','FLOAT_COLOR','CORNER'); at.data.foreach_set('color',np.c_[cc[F.ravel()],np.ones(F.size)].astype(np.float32).ravel())
        me.update(); me.validate(); place(me,f'Pavers_{ch}',C['01_Paving'],'G',props=OBS)
def flat(name,P,z,mat,co,bake='G',props=OBS,uvrot=False,res=None):
    m=MB(); P=[(x,y,z) for x,y in P]; tu,tv=tile(mat); m.poly(P,mat,[((y if uvrot else x)/tu,(x if uvrot else y)/tv) for x,y,_ in P]); return m.build(name,co,bake,props=props)
def ground():
    co=C['01_Paving']; pavers(); flat('Joint_sand',SQUARE,-.013,'joint',co)
    # асфальтовый проезд перед витринами, полотно улицы, грунт
    flat('Asphalt_shopfront',[(-60,14.4),(-1.7,14.4),(15.2,14.4),(24,13.2),(36,13.6),(46,14.5),(46,30),(-60,30)],-.02,'asphalt',co)
    flat('Kerb_strip',[(-1.7,14.4),(15.2,14.4),(15.2,14.55),(-1.7,14.55)],.006,'concrete',co)
    flat('Street',[(46,-140),(100,-140),(100,140),(46,140)],-.03,'road',C['13_Street']); flat('Street_W',[(-150,-60),(-36.6,-60),(-36.6,60),(-150,60)],-.05,'road',C['13_Street'])
    flat('Far_plaza',[(58,-26),(92,-26),(92,26),(58,26)],-.012,'paving_far',C['13_Street'])
    flat('Soil',[(-60,-60),(60,-60),(60,60),(-60,60)],-.06,'soil',co)
    # газоны слегка приподняты
    def lawn(name,poly,hh,mat='grass',n=26):
        P=np.array(poly); x0,y0=P.min(0); x1,y1=P.max(0); gx=np.linspace(x0,x1,n*2); gy=np.linspace(y0,y1,n*2); X,Y=np.meshgrid(gx,gy); D=np.full(X.shape,9.)
        for i in range(len(P)):
            a,b=P[i],P[(i+1)%len(P)]; d=b-a; t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1])/(d@d),0,1); D=np.minimum(D,np.hypot(X-a[0]-t*d[0],Y-a[1]-t*d[1]))
        ins=inpoly(X,Y,poly); Z=np.where(ins,hh*(1-np.exp(-D/1.4))+.012*np.random.default_rng(3).standard_normal(X.shape)-.01,-.04); V=np.c_[X.ravel(),Y.ravel(),Z.ravel()]; k=n*2; F=[(j*k+i,j*k+i+1,(j+1)*k+i+1,(j+1)*k+i) for j in range(k-1) for i in range(k-1) if ins[j:j+2,i:i+2].any()]
        m=MB(); m.mesh(V,F,mat,V[:,:2]/1.6,smooth=True); m.build(name,co,'G',props=OBS)
    lawn('Lawn_east',[(15.8,12.4),(17.95,9.4),(18.35,4.6),(21.5,3.35),(24,3.0),(45,3.2),(45,13.8),(36,13.2),(24,12.6)],.42)
    lawn('Lawn_west',[(-34.6,8.8),(-15.6,7.45),(-11.4,9.15),(-9.9,9.5),(-3.1,9.5),(-2.65,10.7),(-1.85,14.3),(-3.2,20.6),(-15,20.6),(-34,13)],.10)
    lawn('Lawn_south',[(20.7,-8.8),(21.5,-6.75),(34,-6.15),(45,-5.8),(45,-20),(20,-20)],.16)
    lawn('Lawn_southwest',[(-10.6,-15.8),(-16.5,-16.9),(-20.5,-12.9),(-23.6,-11.2),(-29.4,-9.5),(-34,-8.8),(-34,-12),(-26,-14.5),(-20,-20),(-11,-20)],.06)
    lawn('Bed_behind_lattice',[(-9.3,-8.9),(20.4,-8.9),(20.4,-20),(-9.3,-20)],.08,'soil')
    lawn('Bed_shopfront',[(1.4,21.0),(14.5,21.0),(14.5,23.4),(1.4,23.4)],.12,'soil',14)
    m=MB()
    for a,b,c_,d in HATCH: # люки: рама, плита, утопленные ручки
        cx,cy=(a+c_)/2,(b+d)/2; m.box((cx,cy,-.004),(c_-a,d-b,.03),'metal_steel',bevel=.004); m.box((cx,cy,.008),(c_-a-.09,d-b-.09,.012),'concrete_lid',bevel=.003)
        for s in(-1,1): m.cyl((cx+s*(c_-a)*.3,cy,.0145),.018,.004,'metal_dark',10)
    m.build('Service_hatches',co,'S',props=OBS)
def fountain():
    """сухой фонтан: плита вровень с мощением, лоток рамкой, приёмная пластина с соплами"""
    co=C['02_Fountain']; m=MB(); p=.292; r=np.random.default_rng(4); nx=int(round((FX1-FX0-.12)/p)); ny=int(round((FY1-FY0-.12)/p)); px=(FX1-FX0-.12)/nx; py=(FY1-FY0-.12)/ny; gx1=7.29; gx0=FX0+(FX1-gx1); gy=.99; gw=.205
    flat('Fountain_base',[(FX0,FY0),(FX1,FY0),(FX1,FY1),(FX0,FY1)],-.010,'joint',co); c0=-.03
    # плиты по зонам: внешний пояс, внутреннее поле; лоток проходит между ними
    def field(x0,x1,y0,y1):
        nx=max(1,round((x1-x0)/p)); ny=max(1,round((y1-y0)/p)); px=(x1-x0)/nx; py=(y1-y0)/ny
        for i in range(nx):
            for j in range(ny): t=r.normal(1,.05); m.box((x0+(i+.5)*px,y0+(j+.5)*py,-.006+r.normal(0,.0009)),(px-.008,py-.008,.022),'tile',bevel=.0035,col=(t,t*.995,t*.98))
    X0,X1,Y0,Y1=FX0+.06,FX1-.06,FY0+.06,FY1-.06; ya,yb=c0-gy,c0+gy
    field(X0,X1,Y0,ya); field(X0,X1,yb,Y1); field(X0,gx0,ya,yb); field(gx1,X1,ya,yb); field(gx0+gw,gx1-gw,ya+gw,yb-gw)
    for y in(FY0+.03,FY1-.03): m.box(((FX0+FX1)/2,y,-.003),(FX1-FX0,.052,.022),'concrete_lid',bevel=.004)
    for x in(FX0+.03,FX1-.03): m.box((x,(FY0+FY1)/2,-.003),(.052,FY1-FY0-.12,.022),'concrete_lid',bevel=.004)
    m.build('Fountain_slabs',co,'S',props=dict(evidence='observed',note='участок x от -6 до 5,2 м под камерой в видео не виден: раскладка продолжена'))
    # решётчатые лотки: рама + поперечные прутья, дно
    m=MB(); 
    def run(x0,y0,x1,y1):
        L=math.hypot(x1-x0,y1-y0); ax=x1!=x0; n=int(L/.0215)
        for s in(-1,1):
            c=((x0+x1)/2+(0 if ax else s*(gw/2-.008)),(y0+y1)/2+(s*(gw/2-.008) if ax else 0),0); m.box(c,(L if ax else .016,.016 if ax else L,.018),'metal_grate')
        for k in range(n):
            t=(k+.5)/n; m.box((x0+(x1-x0)*t,y0+(y1-y0)*t,-.001),(.0085 if ax else gw-.03,gw-.03 if ax else .0085,.012),'metal_grate',skip=((2,-1),))
        m.box(((x0+x1)/2,(y0+y1)/2,-.055),(L if ax else gw,gw if ax else L,.004),'joint')
    c0=-.03; run(gx1-gw/2,c0-gy,gx1-gw/2,c0+gy); run(gx0+gw/2,c0-gy,gx0+gw/2,c0+gy)
    for s in(-1,1): run(gx0+gw,c0+s*(gy-gw/2),gx1-gw,c0+s*(gy-gw/2))
    m.build('Fountain_slot_drains',co,'S',props=dict(evidence='observed',note='дальняя сторона рамки замкнута по симметрии'))
    m=MB(); x,y=6.03,-.09; m.box((x,y,.004),(.43,.39,.02),'concrete_lid',bevel=.004); m.cyl((x+.02,y,.0155),.15,.003,'metal_steel',32); m.cyl((x-.06,y,.018),.058,.003,'metal_dark',20)
    for k in range(6): a=k*math.pi/3; m.cyl((x-.06+.032*math.cos(a),y+.032*math.sin(a),.0205),.008,.003,'metal_steel',8)
    for i in(-1,1):
        for j in(-1,1): m.cyl((x+i*.18,y+j*.16,.016),.009,.004,'metal_steel',8)
    m.build('Fountain_nozzle_plate',co,'S',props=OBS)
# ───────────────────────── 03 навес
PX=[11.9-2.89*k for k in range(8)]; PYF,PYB,FY=-5.85,-8.62,-5.22
def canopy():
    co=C['03_Canopy']; X=np.array([1,0,0.]);Z=np.array([0,0,1.]);Yp=np.array([0,1.,0]); r=np.random.default_rng(6)
    m=MB(); m.box((0,0,1.23),(.155,.155,2.46),'wood_canopy',bevel=.007); m.box((0,0,.012),(.175,.175,.024),'metal_dark',bevel=.003); me=m.build('Canopy_post',co,'S',(PX[0],PYF,0),props=OBS).data
    for i,x in enumerate(PX[1:]): place(me,f'Canopy_post_{i+2}',co,'S',(x,PYF,0),props=OBS)
    m=MB(); m.box((0,0,1.18),(.15,.12,2.36),'wood_lattice',bevel=.007); me=m.build('Lattice_post',co,'S',(PX[0],PYB,0),props=OBS).data
    for i,x in enumerate(PX[1:]): place(me,f'Lattice_post_{i+2}',co,'S',(x,PYB,0),props=OBS)
    xa,xb=PX[-1]-.72,PX[0]+.72; L=xb-xa; xc=(xa+xb)/2
    m=MB(); m.box((xc,PYF,2.525),(L-.1,.10,.13),'wood_canopy',bevel=.006); m.box((xc,PYB,2.41),(L-.1,.12,.15),'wood_canopy',bevel=.006)
    for x in PX: # стропила по осям стоек
        m.box((x,(PYF+PYB)/2-.0,2.46),(.09,abs(PYB-PYF)-.1,.12),'wood_canopy',R=np.array([[1,0,0],[0,math.cos(.052),-math.sin(.052)],[0,math.sin(.052),math.cos(.052)]]),bevel=.005)
    for x0,x1 in zip(PX,PX[1:]): # раскосы под потолком, тёмные диагонали в кадрах
        a=np.array([x0-.08,PYB+.1,2.41]); b=np.array([(x0+x1)/2,PYF-.05,2.53]); d=b-a; an=math.atan2(d[1],d[0]); m.box((a+b)/2,(np.linalg.norm(d),.055,.09),'wood_canopy',R=rotz(an),bevel=.004)
    m.build('Canopy_beams',co,'S',props=OBS)
    m=MB(); n=int(L/.121) # потолок: отдельные доски поперёк навеса
    for i in range(n):
        x=xa+(i+.5)*L/n; t=r.normal(1,.07); y0,y1=FY-.02,PYB-.42; m.box((x,(y0+y1)/2,2.60),(L/n-.006,y0-y1,.022),'wood_ceiling',R=np.array([[1,0,0],[0,math.cos(.03),-math.sin(.03)],[0,math.sin(.03),math.cos(.03)]]))
    m.build('Canopy_ceiling_boards',co,'S',props=OBS)
    m=MB(); m.box((xc,(FY+PYB)/2-.2,2.685),(L+.08,FY-PYB+.55,.035),'metal_dark',R=np.array([[1,0,0],[0,math.cos(.03),-math.sin(.03)],[0,math.sin(.03),math.cos(.03)]])); m.box((xc,FY+.045,2.70),(L+.10,.035,.065),'metal_dark',bevel=.006)
    for x in np.arange(xa+1,xb,2.0): m.box((x,FY+.047,2.70),(.006,.041,.069),'metal_grey')
    m.build('Canopy_roof_edge',co,'S',props=OBS)
    # фриз «шеврон»: 4 доски ёлочкой к каждой стойке + треугольная вставка
    top=2.685; bw=.148; sl=.52/1.445
    m=MB(); 
    ends=[(PX[0]+.72,PX[0])]+[p for a,b in zip(PX,PX[1:]) for p in((((a+b)/2),a),(((a+b)/2),b))]+[(PX[-1]-.72,PX[-1])]
    for xe,xv in ends:
        s=1 if xe>xv else -1; w=abs(xe-xv); 
        for k in range(6):
            lo=2.10+k*bw; p=[(0,lo),(w,lo+sl*w),(w,lo+sl*w+bw-.007),(0,lo+bw-.007)]; p=clip_rect(p,.003,w-(.0 if w<1 else .002),2.0,top)
            if len(p)>=3: m.extrude([(s*u,z) for u,z in p],(xv,FY-.032+r.normal(0,.0015),0),X,Z,Yp,.032,'wood_fascia',ang=s*math.atan(sl))
        b=clip_rect([(0,2.11),(w,2.11+sl*w),(w,top),(0,top)],0,w,2,top); m.extrude([(s*u,z) for u,z in b],(xv,FY-.05,0),X,Z,Yp,.015,'wood_dark')
        for k in range(4): # саморезы у стыка (видны как точки на светлых участках)
            for du in(.07,.13): m.cyl((xv+s*du,FY+.001,2.10+(k+.45)*bw+sl*du),.0055,.004,'metal_steel',6,axis=1)
    for x in(xa,xb): # торцы
        for k in range(4): m.box((x,(FY+PYB)/2-.18,2.69-k*.148),(.03,FY-PYB+.40,.141),'wood_fascia') if k<1 else None
    m.build('Canopy_chevron_fascia',co,'S',props=OBS)
    # решётка: 7 пролётов x 2 полупанели, рейки V-образно
    slt=.44; pitch=.129; hw=.058
    for b,(x0,x1) in enumerate(zip(PX,PX[1:])):
        m=MB(); xm=(x0+x1)/2; m.box((xm,PYB,1.40),(.072,.075,1.86),'wood_lattice',bevel=.004); m.box((xm,PYB+.005,.385),(2.89-.155,.05,.165),'wood_lattice',bevel=.006); m.box((xm,PYB,2.335),(2.89-.155,.05,.05),'wood_lattice')
        for s,xe,xv in((1,x0-.077,xm+.036),(-1,x1+.077,xm-.036)):
            w=abs(xe-xv); 
            for k in range(-6,18):
                z=.50+k*pitch+r.normal(0,.0012); p=clip_rect([(0,z),(w,z+slt*w),(w,z+slt*w+hw),(0,z+hw)],0,w,.468,2.33)
                if len(p)>=3:
                    t=.028; m.extrude([(s*u,q) for u,q in p],(xv,PYB+.004,0),X,Z,Yp,t,'wood_lattice',ang=s*math.atan(slt))
        m.build(f'Lattice_bay_{b+1}',co,'S',props=OBS)
    m=MB(); LT=[]
    for x,y,rad in[(5.86,-7.45,.115),(4.97,-6.9,.07),(2.82,-7.62,.115),(1.91,-6.89,.07),(-1.98,-7.68,.115),(-4.7,-7.2,.115),(9.86,-7.5,.10),(10.75,-7.4,.10),(-7.25,-6.6,.06)]:
        z=2.545-.03*(FY-y)*1.; m.cyl((x,y,z),rad+.014,.05,'frame_white',24); m.cyl((x,y,z-.028),rad,.008,'e_down',24); LT.append((x,y,z-.05,rad))
    m.build('Canopy_downlights',co,'N',props=OBS)
    for i,(x,y,z,rad) in enumerate(LT): light('AREA',f'L_down_{i}',(x,y,z),34*(rad/.115)**1.3,(1,.80,.56),rad*2,aim=(0,0,-1))
    # табличка с правилами
    m=MB(); m.poly([(.158,0,-.265),(-.158,0,-.265),(-.158,0,.265),(.158,0,.265)],'rules',[(0,0),(1,0),(1,1),(0,1)]); m.box((0,-.012,0),(.325,.02,.54),'metal_dark',bevel=.002)
    m.build('Fountain_rules_board',C['12_Signs'],'S',(PX[4]+.13,FY+.075,2.42),props=dict(evidence='observed',note='текст ниже заголовка в видео нечитаем: штрихи'))
# ───────────────────────── 04 пергола
GX=[1.18+2.73*k for k in range(5)]; GYF,GYB=12.3,13.42
def pergola():
    co=C['04_Pergola']; r=np.random.default_rng(8); m=MB()
    for y in(GYF,GYB): m.box((0,y,1.1),(.165,.165,2.2),'wood_pergola',bevel=.007); m.box((0,y,.01),(.18,.18,.02),'metal_dark')
    m.box((0,(GYF+GYB)/2,2.2),(.12,GYB-GYF,.14),'wood_pergola',bevel=.005)
    for k in range(19): m.box((0,(GYF+GYB)/2,.22+k*.102),(.045,GYB-GYF-.165,.034),'wood_pergola',R=np.array([[math.cos(.35),0,math.sin(.35)],[0,1,0],[-math.sin(.35),0,math.cos(.35)]]))
    me=m.build('Pergola_portal',co,'S',(GX[0],0,0),props=OBS).data
    for i,x in enumerate(GX[1:]): place(me,f'Pergola_portal_{i+2}',co,'S',(x,0,0),props=OBS)
    m=MB(); xa,xb=GX[0]-.12,GX[-1]+.12
    for y in(GYF-.02,GYB+.02): m.box(((xa+xb)/2,y,2.29),(xb-xa,.09,.20),'wood_pergola',bevel=.006)
    # крыша: складчатые щиты с переменным свесом, светлая кромка
    for i in range(8):
        x0=xa-.1+i*(xb-xa+.2)/8; x1=x0+(xb-xa+.2)/8; dy=.30 if i%2 else .12; tl=.028 if i%2 else -.028; w=x1-x0
        R=np.array([[math.cos(tl),0,-math.sin(tl)],[0,1,0],[math.sin(tl),0,math.cos(tl)]]); m.box(((x0+x1)/2,(GYF+GYB)/2-.05,2.455),(w+.01,GYB-GYF+.36+dy,.035),'wood_pergola',R=R,bevel=.004); m.box(((x0+x1)/2,GYF-.24-dy/2,2.455),(w+.012,.022,.10),'metal_grey' if i%2 else 'wood_pergola',R=R,bevel=.003)
    m.build('Pergola_roof',co,'S',props=OBS)
    def rope(m,a,b): m.tube([a,b],.008,'rope',6,False)
    for i,(x0,w) in enumerate(((1.98,1.12),(GX[3]+.62,1.12))):
        m=MB(); z=.40; yc=(GYF+GYB)/2; m.box((x0+w/2,yc,z),(w,.26,.045),'wood_swing' if i else 'wood_pergola',bevel=.008)
        for x in(x0+.05,x0+w-.05):
            rope(m,(x,yc,z),(x,yc,2.2)); m.sphere((x,yc,z-.03),.016,'metal_steel',8,5); m.tube([(x-.03,yc,2.2),(x,yc,2.17),(x+.03,yc,2.2)],.006,'metal_steel',5)
        m.build(f'Swing_plank_{i+1}',co,'S',props=OBS)
    m=MB(); n=20 # качели-шезлонг: рейки по профилю
    prof=[(-.40,.02),(-.30,-.03),(-.12,-.05),(.06,-.02),(.17,.07),(.25,.22),(.33,.40),(.40,.55)]; P=np.array(prof); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for k in range(n):
        q=(k+.5)/n*t[-1]; y,z=np.interp(q,t,P[:,0]),np.interp(q,t,P[:,1]); e=1e-2; a=math.atan2(np.interp(q+e,t,P[:,1])-np.interp(q-e,t,P[:,1]),np.interp(q+e,t,P[:,0])-np.interp(q-e,t,P[:,0])); m.box((0,y,z),(1.28,.050,.024),'wood_swing',R=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]),bevel=.004)
    for x in(-.5,.5):
        m.tube([(x,y,z-.025) for y,z in prof],.014,'metal_dark',6); rope(m,(x*1.18,-.28,.0),(x*1.12,.0,1.72)); rope(m,(x*1.18,.32,.40),(x*1.12,.0,1.72))
    me=m.build('Swing_lounger_1',co,'S',(GX[1]+1.36,(GYF+GYB)/2,.50),.06,props=OBS).data; place(me,'Swing_lounger_2',co,'S',(GX[2]+1.36,(GYF+GYB)/2,.50),-.05,props=OBS)
# ───────────────────────── 05 мебель
def long_bench(name,x0,x1,y,face,back=True,mat='wood_bench',rot=0,ctr=None,segs=2):
    """face=+1 — лицом к +Y"""
    m=MB(); L=x1-x0; sg=L/segs
    for s in range(segs):
        cx=-L/2+(s+.5)*sg
        for j in range(3): m.box((cx,face*(.0-.155*(j-1)),.455),(sg-.008,.146,.075),mat,bevel=.007)
        if back:
            for z in(.66,.815): m.box((cx,-face*.275,z),(sg-.008,.042,.138),mat,bevel=.007)
        for fx in(-sg/2+.35,sg/2-.35):
            x=cx+fx; 
            for yy in(-.17,.17): m.box((x,yy,.205),(.05,.05,.41),'metal_dark',bevel=.003)
            m.box((x,0,.405),(.05,.62,.03),'metal_dark')
            if back: m.box((x,-face*.306,.60),(.05,.018,.42),'metal_dark')
            for j in range(3):
                for q in(-.013,.013): m.cyl((x+q,face*(-.155*(j-1)),.4935),.006,.003,'metal_steel',6)
            for z in(.63,.69): m.cyl((x,face*.231,z-.22),.009,.004,'metal_steel',8,axis=1)
    c=ctr or ((x0+x1)/2,y); return m.build(name,C['05_Furniture'],'S',(c[0],c[1],0),rot,props=OBS)
def slat_bin(name,x,y,hh=.80,mat='wood_bench',rot=0,frame=True):
    m=MB(); w=.42; 
    for a in range(4):
        R=rotz(a*math.pi/2)
        for k in range(5): m.box(R@np.array([(-2+k)*.074,-w/2+.012,.07+(hh-.07)/2]),(.068,.02,hh-.07),mat,R=R,bevel=.003)
    for i in(-1,1):
        for j in(-1,1): m.box((i*(w/2+.008),j*(w/2+.008),(hh+(.23 if frame else 0))/2),(.022,.022,hh+(.23 if frame else 0)),'metal_dark')
    m.box((0,0,.05),(w,w,.02),'metal_dark'); m.box((0,0,hh-.02),(w-.05,w-.05,.02),'metal_dark')
    if frame:
        for a in range(4): R=rotz(a*math.pi/2); m.box(R@np.array([0,-w/2-.008,hh+.22]),(w+.03,.022,.02),'metal_dark',R=R)
        m.box((0,0,hh+.232),(w+.03,w+.03,.008),'metal_dark') if hh>.85 else m.box((0,0,hh+.10),(.03,.03,.22),'metal_dark')
    else: m.box((0,0,hh+.01),(w+.05,w+.05,.03),'concrete_lid',bevel=.004)
    return m.build(name,C['05_Furniture'],'S',(x,y,0),rot,props=OBS)
def taper(m,c,w0,w1,d0,d1,z0,z1,mat):
    V=[(c[0]+i*w/2,c[1]+j*d/2,z) for w,d,z in((w0,d0,z0),(w1,d1,z1)) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]; V=np.array(V)
    for f in((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)): m.poly(V[list(f)],mat)
def wave_bench(name,x,y,rot,w=1.6):
    P=np.array([(.40,.05),(.50,.18),(.53,.32),(.47,.42),(.30,.43),(.08,.40),(-.08,.44),(-.17,.58),(-.24,.76),(-.33,.90),(-.45,.93)]); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; m=MB(); n=int(t[-1]/.062)
    for k in range(n):
        q=(k+.5)/n*t[-1]; f=lambda s,i:np.interp(s,t,P[:,i]); a=math.atan2(f(q+.02,1)-f(q-.02,1),f(q+.02,0)-f(q-.02,0)); m.box((0,f(q,0),f(q,1)),(w,.043,.024),'wood_seat',R=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]),bevel=.005)
    for s in(-1,1):
        x0=s*(w/2-.10); body=[(p[0]*.93,p[1]*.95) for p in P]+[(-.40,.60),(-.30,.0),(.45,.0)]; m.extrude(body,(x0-.02,0,0),(0,1,0),(0,0,1),(1,0,0),.04,'concrete_side')
    return m.build(name,C['05_Furniture'],'S',(x,y,0),rot,props=OBS)
def furniture():
    co=C['05_Furniture']; m=MB()
    for k in range(5): m.box((-.296+k*.148,0,.742),(.142,1.76,.038),'wood_table',bevel=.006)
    m.box((0,0,.712),(.66,1.5,.022),'metal_dark')
    for s in(-1,1): taper(m,(0,s*.66),.40,.70,.20,.32,0,.722,'metal_dark')
    tb=m.build('Picnic_table_1',co,'S',(-1.72,-7.2,0),props=OBS).data; m=MB()
    for k in range(3): m.box((-.122+k*.122,0,.445),(.117,1.62,.036),'wood_table',bevel=.006)
    for s in(-1,1): taper(m,(0,s*.63),.22,.345,.16,.26,0,.427,'metal_dark')
    for k in range(3):
        for s in(-1,1): m.cyl((-.122+k*.122,s*.63,.464),.006,.003,'metal_steel',6)
    bn=m.build('Picnic_bench_1a',co,'S',(-2.52,-7.15,0),props=OBS).data; place(bn,'Picnic_bench_1b',co,'S',(-.98,-7.15,0),props=OBS)
    for i,x in enumerate((-4.62,-7.42)):
        place(tb,f'Picnic_table_{i+2}',co,'S',(x,-7.22,0),props=OBS); place(bn,f'Picnic_bench_{i+2}a',co,'S',(x-.92,-7.3,0),props=OBS); place(bn,f'Picnic_bench_{i+2}b',co,'S',(x+.78,-7.3,0),props=OBS)
    long_bench('Canopy_bench',.98,4.85,-7.72,1); slat_bin('Bin_canopy_1',5.55,-8.02); slat_bin('Bin_canopy_2',.30,-7.93)
    long_bench('Bench_north',-9.75,-3.95,10.12,-1); slat_bin('Bin_north',-3.08,9.92,.93)
    # бетонная стойка-прилавок: сужается книзу, толстая крышка
    m=MB(); taper(m,(10.0,-7.5),3.75,4.62,.62,.86,0,.95,'concrete'); m.box((10.0,-7.5,1.005),(4.74,.98,.115),'concrete_lid',bevel=.010); m.build('Concrete_counter',co,'S',props=OBS)
    # подиум: семиугольная бетонная чаша-сцена
    P=[(13.15,8.85),(12.36,7.2),(12.30,5.5),(12.95,4.45),(13.75,4.12),(16.6,4.10),(17.45,4.75),(17.55,6.2),(16.7,7.9),(15.2,8.95)]; m=MB(); m.extrude(P,(0,0,-.02),(1,0,0),(0,1,0),(0,0,1),.36,'concrete_side')
    c=np.mean(P,0); Pi=[tuple(c+(np.array(p)-c)*1.004) for p in P]; ux=np.array([.80,.60]); uy=np.array([-.60,.80]); Q=np.array([(np.dot(np.array(p)-c,ux),np.dot(np.array(p)-c,uy)) for p in Pi]); lo,hi=Q[:,1].min(),Q[:,1].max(); n=int((hi-lo)/.16)
    if Q[:,0]@np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)@Q[:,1]<0: Q=Q[::-1]
    for k in range(n):
        q=clip_rect([tuple(a) for a in Q],-9,9,lo+k*(hi-lo)/n+.003,lo+(k+1)*(hi-lo)/n-.003)
        if len(q)>2: m.extrude(q,(c[0],c[1],.34),(ux[0],ux[1],0),(uy[0],uy[1],0),(0,0,1),.038,'stone_top')
    m.build('Stage_podium',co,'S',props=OBS)
    for i,(x,y) in enumerate(((23.35,-7.15),(27.9,-7.25),(32.3,-7.1))): wave_bench(f'Wave_bench_{i+1}',x,y,0)
    slat_bin('Bin_avenue',21.95,-7.05,.92,'wood_pergola',0,False); wave_bench('Slatted_seat_south',19.3,-11.9,-math.pi/2-.25,2.9)
    # велопарковки
    def hoop(m,a,b,h,w=.022): a,b=np.array(a,float),np.array(b,float); r_=.10; d=(b-a)/np.linalg.norm(b-a); m.tube([(*a,0),(*a,h-r_),(*(a+d*.03),h-.03),(*(a+d*r_),h),(*(b-d*r_),h),(*(b-d*.03),h-.03),(*b,h-r_),(*b,0)],w,'metal_steel',8,False)
    m=MB()
    for i,(x,y) in enumerate(((-14.95,7.35),(-14.35,7.72),(-13.68,8.02),(-12.93,8.35),(-12.2,8.68),(-11.5,9.0))): hoop(m,(x,y),(x-.60,y+.52),.84)
    m.box((-11.8,9.26,.42),(.42,.012,.34),'metal_grey',R=rotz(-.715)); m.build('Bike_racks_north',co,'S',props=OBS)
    m=MB()
    for i in range(9): hoop(m,(24.7+i*.62,2.78),(24.7+i*.62,2.05),.86)
    m.tube([(24.7,2.42,.86),(29.66,2.42,.86)],.018,'metal_steel',8); m.build('Bike_racks_avenue',co,'S',props=OBS)
    slat_bin('Bin_west',-30.6,9.2,.78,'plaster_white',0,False)
    c=(-22.1,10.0); m=MB() 
    for j in range(5): m.box((0,-.24+j*.12,.43),(2.0,.105,.045),'wood_dark',bevel=.004)
    for j in range(6): m.box((0,.33+j*.045,.50+j*.105),(2.0,.03,.092),'wood_dark',bevel=.004)
    for s in(-1,1): m.box((s*.86,.03,.2),(.07,.6,.4),'metal_dark')
    m.build('Bench_dark_west',co,'S',(*c,0),-2.72,props=OBS)
    long_bench('Bench_southwest',0,3.55,0,1,mat='wood_bench',rot=math.atan2(2.93,-2.06)+math.pi,ctr=(-20.4,-14.4)); slat_bin('Bin_southwest',-22.4,-13.6,.82,'wood_bench',.6,False)
    m=MB(); m.box((0,0,.35),(.95,.42,.70),'concrete',bevel=.01); m.box((0,0,1.22),(1.12,.40,1.05),'white_paint',bevel=.012); m.build('White_info_box',co,'S',(-24.3,-12.1,0),.62,props=dict(evidence='observed',note='назначение в видео не читается'))
    for i,(x,y,rt,mt) in enumerate(((.95,22.5,.12,'metal_grey'),(31.6,24.0,.1,'metal_grey'))):
        m=MB()
        for j in range(3): m.box((0,-.14+j*.14,.45),(1.8,.125,.04),'wood_canopy',bevel=.004)
        for z in(.62,.77): m.box((0,.24,z),(1.8,.035,.125),'wood_canopy',bevel=.004)
        for s in(-1,1): m.box((s*.7,-.12,.22),(.045,.045,.44),'metal_dark'); m.box((s*.7,.22,.42),(.045,.045,.84),'metal_dark'); m.box((s*.7,.05,.415),(.045,.38,.03),'metal_dark')
        m.build(f'Bench_shopfront_{i+1}',co,'S',(x,y,0),rt,props=OBS)
    slat_bin('Bin_shopfront',2.55,22.7,.95,'wood_dark')
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'build_city.py')).read())
for f in (ground,fountain,canopy,pergola,furniture,near_buildings,far_buildings,lamps,garlands,christmas_tree,vegetation,street,cameras_world):
    t=time.time(); f(); print(f'{f.__name__}: {time.time()-t:.1f} c')
out=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else os.path.join(ROOT,'blender','dima_courtyard.blend')
# округление до 0,12 мм / 1/4096 тайла: глазу незаметно, файл сжимается лучше и проходит в предел GitHub
def rnd(col,attr,n,q): a=np.empty(len(col)*n,np.float32); col.foreach_get(attr,a); col.foreach_set(attr,np.round(a*q)/q)
for me in {o.data for o in sc.objects if o.type=='MESH'}:
    rnd(me.vertices,'co',3,8192)
    for l in me.uv_layers: rnd(l.data,'uv',2,4096)
    for a in me.color_attributes: rnd(a.data,'color',4,512)
    me.update()
sc['facades']=json.dumps(FACES); bpy.ops.file.pack_all(); sc.render.filepath='//'
for im in bpy.data.images: # в файле только относительные пути
    if im.packed_file:
        im.filepath='//../textures/'+os.path.basename(im.filepath)
        for pf in im.packed_files: pf.filepath=im.filepath
for sp in (sp for w in bpy.data.screens for ar in w.areas for sp in ar.spaces if sp.type=='FILE_BROWSER' and sp.params): sp.params.directory=b'_'*600; sp.params.directory=b'//'
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True,relative_remap=False)
tri=0
for o in sc.objects:
    if o.type=='MESH': tri+=sum(len(p.vertices)-2 for p in o.data.polygons)
print('объектов',len(sc.objects),'треугольников',tri,'время',round(time.time()-T0,1))
