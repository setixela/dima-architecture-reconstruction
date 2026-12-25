# Подключается из build_scene.py: здания, фонари, гирлянды, ёлка, растительность, улица, камеры.
def fast(name,V,F,mat,co,col=None,bake='V',uv=None,smooth=True,props=OBS):
    V=np.asarray(V,np.float32).reshape(-1,3); F=np.asarray(F,np.int32); k=F.shape[1]; me=bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.full(len(F),smooth))
    me.materials.append(material(mat)); u=me.uv_layers.new(name='UVMap'); 
    if uv is not None: u.data.foreach_set('uv',np.asarray(uv,np.float32).reshape(-1,2)[F.ravel()].ravel())
    if col is not None: a=me.color_attributes.new('Col','FLOAT_COLOR','CORNER'); a.data.foreach_set('color',np.c_[np.asarray(col)[F.ravel()],np.ones(F.size)].astype(np.float32).ravel())
    me.update(); me.validate(); return place(me,name,co,bake,props=props)
FACES=[]
class Face:
    """фасад: O — начало, U — вправо вдоль стены, N — наружу"""
    def __init__(s,mb,O,U,N): s.m=mb; s.O=np.array([*O,0.]); s.U=np.array([*U,0.]); s.N=np.array([*N,0.]); s.Z=np.array([0,0,1.]); FACES.append((s.O.tolist(),s.U.tolist(),s.N.tolist())); mb.cur=len(FACES)-1
    def p(s,u,z,d=0): return s.O+s.U*u+s.Z*z-s.N*d
    def quad(s,u0,u1,z0,z1,mat,d=0,uv=None):
        if u1-u0<1e-4 or z1-z0<1e-4: return
        q=[s.p(u0,z0,d),s.p(u1,z0,d),s.p(u1,z1,d),s.p(u0,z1,d)]; tu,tv=tile(mat); w=uv or [(u0/tu,z0/tv),(u1/tu,z0/tv),(u1/tu,z1/tv),(u0/tu,z1/tv)]
        if np.dot(np.cross(s.U,s.Z),s.N)<0: q=q[::-1]; w=w[::-1]
        s.m.poly(q,mat,w)
    def bar(s,u0,u1,z0,z1,d0,d1,mat,bevel=0): # d>0 внутрь
        R=np.stack([s.U,-s.N,s.Z],1); s.m.box(s.p((u0+u1)/2,(z0+z1)/2,(d0+d1)/2),(u1-u0,abs(d1-d0),z1-z0),mat,R=R,bevel=bevel)
    def wall(s,u0,u1,z0,z1,mat,zones=(),ops=()):
        us=sorted({u0,u1,*[min(max(o[i],u0),u1) for o in list(ops)+list(zones) for i in(0,1)]}); zs=sorted({z0,z1,*[min(max(o[i],z0),z1) for o in list(ops)+list(zones) for i in(2,3)]})
        for a,b in zip(zs,zs[1:]):
            if b-a<1e-5: continue
            zc=(a+b)/2; run=None
            for c,d in list(zip(us,us[1:]))+[(None,None)]:
                mt=None
                if c is not None and d-c>1e-5:
                    uc=(c+d)/2
                    if not any(o[0]<uc<o[1] and o[2]<zc<o[3] for o in ops):
                        mt=mat
                        for q in zones:
                            if q[0]<uc<q[1] and q[2]<zc<q[3]: mt=q[4]
                elif c is not None: continue
                if run and (mt!=run[2] or c is None): s.quad(run[0],run[1],a,b,run[2]); run=None
                if mt: run=(run[0],d,mt) if run else (c,d,mt)
    def glaz(s,u0,u1,z0,z1,vs=(.5,),hs=(),glass='glass_dark',depth=.16,rev='brick_orange',fw=.055,frame='frame_dark',sill=True):
        """проём: откосы, рама, импосты, стёкла. glass — имя или функция(i,j)"""
        N=s.N
        if depth>0:
            for a,b,c,d in((u0,z0,u0,z1),(u1,z1,u1,z0),(u0,z1,u1,z1),(u1,z0,u0,z0)):
                q=[s.p(a,b,0),s.p(a,b,depth),s.p(c,d,depth),s.p(c,d,0)]; s.m.poly(q if np.dot(np.cross(s.U,s.Z),N)<0 else q[::-1],rev)
        W,Hh=u1-u0,z1-z0; U_=[0,*vs,1]; H_=[0,*hs,1]; d=depth
        for u in U_: c=u0+u*W; c=min(max(c,u0+fw/2),u1-fw/2); s.bar(c-fw/2,c+fw/2,z0,z1,d-.045,d+.02,frame)
        for h in H_: c=z0+h*Hh; c=min(max(c,z0+fw/2),z1-fw/2); s.bar(u0,u1,c-fw/2,c+fw/2,d-.04,d+.02,frame)
        for i in range(len(U_)-1):
            for j in range(len(H_)-1):
                g=glass(i,j) if callable(glass) else glass; ua,ub,za,zb=u0+U_[i]*W,u0+U_[i+1]*W,z0+H_[j]*Hh,z0+H_[j+1]*Hh; s.quad(ua,ub,za,zb,g,d-.005,[(0,0),(1,0),(1,1),(0,1)] if g.startswith(('sign','e_','screen')) else None)
        if sill: s.bar(u0-.03,u1+.03,z0-.03,z0,-.035,depth,'metal_grey')
    def loggia(s,u0,u1,floors,n,out=0.,mid=None,par=.9,glassf=None,frame='frame_dark',side=True,under='spandrel',proj_mat='spandrel'):
        """остеклённая лоджия/балкон: на каждый этаж парапет, стекло, межэтажный пояс; out — вынос"""
        d=-out
        for fi,(zb,zt) in enumerate(floors):
            zp=zb+par; g=glassf or (lambda f,i:'glass_dark')
            for i in range(n):
                a,b=u0+(u1-u0)*i/n,u0+(u1-u0)*(i+1)/n; s.quad(a,b,zb,zp,'spandrel',d); s.quad(a,b,zp,zt,g(fi,i),d+.02)
            for i in range(n+1):
                c=u0+(u1-u0)*i/n; c=min(max(c,u0+.03),u1-.03); s.bar(c-.028,c+.028,zb,zt,d-.03,d+.03,frame)
            for z in(zb+.03,zp,zt-.03): s.bar(u0,u1,z-.03,z+.03,d-.035,d+.03,frame)
            if out>.05 and side:
                for u in(u0,u1):
                    m=max(1,int(out/.6))
                    for k in range(m):
                        A,B=-out+out*k/m,-out+out*(k+1)/m
                        for za,zc,mt in((zb,zp,'spandrel'),(zp,zt,g(fi,0 if u==u0 else n-1))):
                            s.m.poly([s.p(u,za,A),s.p(u,za,B),s.p(u,zc,B),s.p(u,zc,A)],mt)
                        s.bar(u-.025,u+.025,zb,zt,B-.025,B+.025,frame)
                    for z in(zp,zt-.03): s.bar(u-.03,u+.03,z-.025,z+.025,-out,0,frame)
        zs=floors[0][0]
        for (a,b),(c,_) in zip(floors,floors[1:]): s.bar(u0,u1,b,c,d-.02,0.05 if out>.05 else d+.05,proj_mat)
def rnd_glass(r,p_cur=.45,p_lit=.0): 
    v=r.random(); return 'e_win' if v<p_lit else 'glass_curtain' if v<p_lit+p_cur else 'glass_blind' if v<p_lit+p_cur+.15 else 'glass_dark'
def fairy_curtain(name,F,u0,u1,z0,z1,nx,nz,d,mat='e_mini',jit=.03,r=.012):
    m=MB(); q=np.random.default_rng(9)
    for i in range(nx):
        for j in range(nz):
            p=F.p(u0+(u1-u0)*(i+.5)/nx+q.normal(0,jit*.4),z0+(z1-z0)*(j+.5)/nz+q.normal(0,jit),d); m.box(p,(r*1.6,)*3,mat)
    return m.build(name,C['10_Garlands'],'N',props=OBS)
def near_buildings():
    co=C['07_Buildings_Near']; sg=C['12_Signs']; r=np.random.default_rng(12)
    # ── Дом 1 (оранжевый, витрины): плоскость y=29.5
    Y=29.5; X=lambda az:Y*math.tan(math.radians(az-326.8)); m=MB(); F=Face(m,(0,Y),(1,0),(0,-1)); FH=3.16; Z1=5.72; NF=7; top=Z1+FH*NF+.4; xl,xr=X(296.5),X(15.4)
    ops=[];gl=[]
    def win(a,b,k,g,vs=(.5,),hs=(.2,),ht=1.88,mat='brick_orange'): z=Z1+k*FH; ops.append((a,b,z,z+ht)); gl.append((a,b,z,z+ht,vs,hs,g,mat))
    A,B1,P1,C1=(X(310.4),X(313.5)),(X(328.3),X(331.4)),(X(331.4),X(335.2)),(X(335.2),X(338.3)); D,D2,Ew=(X(356.2),X(358.6)),(X(358.6),X(1.35)),(X(1.35),X(3.4)); Fw,G=(X(9.9),X(11.45)),(X(13.0),X(14.4))
    zones=[(X(341.0),X(5.4),4.14,top,'brick_dull')]
    for k in range(NF):
        z=Z1+k*FH
        win(*A,k,'glass_dark' if k<2 else rnd_glass(r),hs=()); win(*B1,k,(lambda i,j:'glass_curtain' if j==0 else 'glass_dark') if k==0 else 'glass_blind'); win(*C1,k,(lambda i,j:'glass_curtain' if (i==0) else 'glass_blind') if k==0 else 'glass_dark' if k==1 else rnd_glass(r))
        win(*D,k,{0:'glass_blind',1:'glass_dark',2:'glass_curtain'}.get(k,rnd_glass(r)),mat='brick_dull'); win(*Ew,k,{0:'glass_dark',1:'glass_blind',2:'glass_dark'}.get(k,rnd_glass(r)),mat='brick_dull'); win(*Fw,k,'glass_dark'); win(*G,k,'glass_curtain' if k==0 else rnd_glass(r))
        zones+=[(P1[0],P1[1],z-.0,z+1.88,'panel_grey'),(D2[0],D2[1],z-.35,z+1.95,'panel_beige'),(Fw[1],G[0],z,z+1.88,'panel_grey')]
    logs=[(X(296.7),X(308.0),8,.0),(X(316.3),X(325.2),5,.0),(X(341.4),X(355.1),10,.55),(X(5.4),X(10.55),5,1.45)]
    for a,b,n,o in logs: ops.append((a,b,Z1 if o<.1 else Z1-.0,top-.6))
    # первый этаж
    gz0,gz1=.12,4.02; shop=[(299.1,301.6),(304.2,307.2),(310.3,313.2),(316.3,319.5),(321.5,324.6),(327.3,331.0),(334.4,338.1),(345.1,346.5),(348.9,352.7),(355.8,358.3),(1.4,3.55),(5.4,6.9),(9.4,11.0),(12.8,14.35)]
    S=[(X(a),X(b)) for a,b in shop]; 
    for a,b in S: ops.append((a,b,gz0,gz1))
    zones.append((xl,xr,0,4.14,'brick_dark')); F.wall(xl,xr,-.05,top,'brick_orange',zones,ops)
    for a,b,z0,z1,vs,hs,g,mt in gl: F.glaz(a,b,z0,z1,vs,hs,g,.15,mt)
    fl=lambda p0:[(Z1+(k*FH if k==0 else k*FH-.18),Z1+k*FH+(2.13 if k==0 else 2.28)) for k in range(NF)]
    def gA(f,i): return 'glass_curtain' if f==0 and i>0 else ('e_bluewin' if f==1 and i in(5,6) else 'glass_dark')
    def gB(f,i): return 'glass_curtain' if f==0 else 'glass_blind' if f==1 and i in(1,2,3) else rnd_glass(r,.3)
    def gC(f,i): return ('glass_curtain' if i in(1,2,3) else 'glass_blind') if f==0 else ('e_win' if f==1 and i in(5,6,7,8) else 'glass_curtain' if f==1 else rnd_glass(r,.3))
    def gD(f,i): return 'glass_curtain' if f<3 and i in(1,2,3) else 'glass_dark'
    for (a,b,n,o),g in zip(logs,(gA,gB,gC,gD)): F.loggia(a,b,fl(0),n,o,par=.62 if o<.1 else .8,glassf=g)
    for a,b,n,o in logs[2:]: F.bar(a-.02,b+.02,Z1-.85 if o<1 else Z1-.62,Z1+.02,-o-.03,0,'panel_beige' if o>1 else 'panel_grey',.01); 
    F.bar(xl-.05,xr+.05,4.10,4.18,-.06,.02,'metal_grey'); F.bar(xl,xr,4.58,4.66,-.09,0,'pipe'); F.bar(xl-.06,xr+.06,top-.05,top+.08,-.12,.3,'metal_dark')
    for u,z0,z1 in((X(315.2),1.0,5.75),(X(315.5),1.0,4.5),(X(308.2),1.2,5.7),(X(334.3),4.2,8.2),(X(359.6),.3,8.0),(X(.45),.3,8.0),(X(307.9),2.,8)): m.tube([F.p(u,z0,-.07),F.p(u,z1,-.07)],.045,'pipe',8)
    # заполнение витрин
    gls=['glass_dark']*len(S)
    for i,(a,b) in enumerate(S):
        if i in(2,4,9): F.glaz(a,b,gz0,2.55,(.33,.66) if i==2 else (.5,),(),'glass_blind' if i==2 else 'glass_dark' if i!=4 else 'glass_curtain',.22,'brick_dark'); F.quad(a,b,2.55,gz1,'spandrel',.18)
        elif i==8: F.glaz(a,b,gz0,2.5,(.27,.5,.73),(.86,),lambda i_,j:'e_lobby' if j==0 and i_!=1 else 'glass_blind',.2,'brick_dark'); F.quad(a,b,2.5,gz1,'brick_dark',0)
        elif i==0: F.glaz(a,b,gz0,2.35,(.5,),(.55,),lambda i_,j:'e_shop' if j else 'glass_dark',.2,'brick_dark'); F.quad(a,b,2.35,gz1,'panel_grey',.12)
        elif i==1: F.glaz(a,b,gz0,1.9,(.5,),(),'glass_dark',.2,'brick_dark'); F.quad(a,b,1.9,gz1,'panel_grey',.12)
        elif i==3: F.glaz(a,b,gz0,gz1,(.5,),(.62,),lambda i_,j:'e_shop' if j==0 and i_==0 else 'glass_dark',.2,'brick_dark')
        elif i==5: F.quad(a,b,gz0,gz1,'spandrel',.25); F.bar((a+b)/2-.55,(a+b)/2+.75,gz0,2.45,.2,.26,'metal_dark'); F.bar((a+b)/2+.1,(a+b)/2+.4,1.6,1.78,.17,.2,'white_paint'); F.quad(b-.55,b-.15,3.0,3.8,'e_lobby',.22)
        elif i==10: F.glaz(a,b,gz0,3.2,(.5,),(.8,),'e_shop',.2,'brick_dark'); F.quad(a,b,3.2,gz1,'brick_dark',0)
        elif i==11: F.glaz(a,b,gz0,2.5,(.45,),(),lambda i_,j:'e_white' if i_==0 else 'e_blue',.2,'brick_dark'); F.quad(a,b,2.5,gz1,'spandrel',.1)
        elif i==12: F.glaz(a,b,.35,2.9,(.5,),(.75,),'e_magenta',.2,'brick_dark'); F.quad(a,b,2.9,gz1,'spandrel',.1); F.quad(a,b,gz0,.35,'spandrel',.1)
        elif i==13: F.glaz(a,b,gz0,3.0,(.5,),(.8,),'e_white',.2,'brick_dark'); F.quad(a,b,3.0,gz1,'spandrel',.1)
        else: F.glaz(a,b,gz0 if i!=6 else .9,gz1 if i!=6 else 3.4,(.5,),(.75,),'glass_dark',.2,'brick_dark'); (F.quad(a,b,gz0,.9,'brick_dark'),F.quad(a,b,3.4,gz1,'spandrel',.1)) if i==6 else None
    # боковые стены и кровля
    Face(m,(xl,43),(0,-1),(-1,0)).wall(0,43-Y,-.05,top,'brick_orange'); Face(m,(xr,Y),(0,1),(1,0)).wall(0,14,-.05,top,'brick_orange'); m.poly([(xl,Y,top),(xr,Y,top),(xr,43,top),(xl,43,top)],'metal_dark')
    m.build('House_orange_shopfront',co,'B',props=dict(evidence='observed',note='этажи выше угла 20° в кадр не попали: ритм продолжен'))
    fairy_curtain('Fairy_curtain_loggia',F,X(348.9),X(354.0),Z1+FH-.1,Z1+FH+2.05,22,17,-.66,r=.019)
    fairy_curtain('Fairy_tree_blue',F,X(306.1),X(306.9),Z1+FH+.0,Z1+FH+1.9,5,20,-.08,'e_t_blue',.05,.02); fairy_curtain('Fairy_window_white',F,X(299.9),X(301.2),Z1+FH-.7,Z1+FH+1.3,7,12,-.08,'e_mini',.07,.008)
    m=MB(); F=Face(m,(0,Y),(1,0),(0,-1))
    def plate(a,b,z0,z1,mat,d=-.12): F.quad(a,b,z0,z1,mat,d,[(0,0),(1,0),(1,1),(0,1)])
    plate(X(297.8),X(302.4),2.55,3.45,'sign_market'); plate(X(304.5),X(306.8),2.45,2.98,'sign_atelier'); plate(X(310.1),X(313.5),2.78,4.05,'sign_veg'); plate(X(316.4),X(325.4),2.88,3.65,'sign_meat')
    for a,b,z0,z1,mt in((X(304.65),X(306.6),2.05,2.35,'e_white'),(X(301.5),X(302.1),1.7,1.98,'e_t_pink'),(X(1.1),X(3.3),4.0,4.24,'e_panel'),(X(1.05),X(3.45),2.75,2.95,'e_warm'),(X(3.2),X(3.5),.2,2.95,'e_warm'),(X(7.05),X(7.5),2.2,3.3,'e_green'),(X(7.3),X(7.5),.35,2.2,'e_green'),(X(11.0),X(11.15),.2,3.1,'e_green'),(X(9.4),X(11.1),.15,.28,'e_green'),(X(14.0),X(14.3),.1,3.05,'e_green'),(X(11.9),X(14.2),3.2,3.75,'e_white'),(X(12.9),X(14.2),3.0,3.12,'e_green'),(X(5.6),X(6.9),.05,.14,'e_green')): F.bar(a,b,z0,z1,-.16,-.06,mt)
    for az,z in((326.9,2.62),(347.0,2.5),(354.3,2.52)): p=F.p(X(az),z,-.13); m.sphere(p,.13,'e_globe',14,8); m.cyl(F.p(X(az),z,-.03),.09,.05,'metal_dark',12,axis=1)
    m.build('Shop_signs_and_wall_lights',sg,'N',props=dict(evidence='observed',note='номера квартир над подъездом намеренно не перенесены'))
    for i,(az,z) in enumerate(((326.9,2.62),(347.0,2.5),(354.3,2.52))): light('POINT',f'L_globe_{i}',F.p(X(az),z,-.32),105,(.92,.96,1),.13)
    for n,az,z,p,c in(('meat',321,3.2,40,(.82,.92,1)),('veg',311.8,3.3,14,(.1,1,.35)),('market',300,3,10,(1,.85,.7)),('green1',7.3,2.4,45,(.06,1,.35)),('green2',14.1,1.8,95,(.12,1,.45)),('white2',13.4,1.8,60,(.88,.95,1)),('mag',10.2,1.7,30,(1,.3,.8)),('led',2.6,2.8,40,(1,.74,.5)),('lobby',351,1.6,18,(.93,.97,1))): light('POINT','L_shop_'+n,F.p(X(az),z,-.6),p,c,.25)
    light('POINT','L_green_soffit',F.p(X(8),4.6,-.6),16,(.08,1,.4),.2)
    # ── Дом 2 (оранжевый справа): торец y=14.1 и фасад x=-30.4
    m=MB(); XF=-30.4; Yc=14.1; Yf=lambda az:-XF*math.tan(math.radians(az-236.8)); Xs=lambda az:-Yc/math.tan(math.radians(az-236.8)); F=Face(m,(XF,0),(0,1),(1,0)); Z2=6.12; top=Z2+FH*7+.4; y1=43.; ops=[];gl=[];zones=[(Yc,Yf(265.4),0,4.85,'brick_dark'),(Yf(265.4),y1,0,4.85,'spandrel')]
    w1,p1,w2,lg,w3,p3=(Yf(264.15),Yf(266.35)),(Yf(266.35),Yf(269.1)),(Yf(269.1),Yf(270.5)),(Yf(274.3),Yf(279.2)),(Yf(279.5),Yf(281.0)),(Yf(281),Yf(283.0)); st=[(Yf(283.05),Yf(283.95),1.55),(Yf(286.45),Yf(287.3),.25),(Yf(289.5),Yf(290.25),1.45)]
    for k in range(7):
        z=Z2+k*FH; ops+= [(*w1,z,z+1.9),(*w2,z,z+1.9),(*w3,z,z+1.9)]; gl+=[(*w1,z,z+1.9,(.55,),(.22,),'glass_blind'),(*w2,z,z+1.9,(.5,),(.22,),'glass_dark'),(*w3,z,z+1.9,(.5,),(.22,),rnd_glass(r,.3))]; zones+=[(*p1,z,z+1.9,'panel_beige'),(*p3,z,z+1.9,'panel_grey')]
        for a,b,dz in st: ops.append((a,b,z-dz,z-dz+1.62)); gl.append((a,b,z-dz,z-dz+1.62,(),(.18,),'e_wincool'))
    ops.append((*lg,Z2-.35,top-.6)); F.wall(Yc,y1,-.05,top,'brick_orange',zones,ops)
    for a,b,z0,z1,vs,hs,g in gl: F.glaz(a,b,z0,z1,vs,hs,g,.15)
    F.loggia(*lg,[(Z2+k*FH-.35,Z2+k*FH+2.0) for k in range(7)],6,0,par=1.05,glassf=lambda f,i:'glass_curtain' if r.random()<.6 else 'glass_dark')
    F.bar(Yc,y1,4.82,4.90,-.06,.02,'metal_grey'); F.bar(Yc,y1,5.42,5.52,-.09,0,'metal_dark'); F.bar(Yc-.1,y1,top-.05,top+.08,-.12,.3,'metal_dark')
    for u in np.arange(Yf(266),y1,1.9): F.bar(u-.03,u+.03,0,4.8,-.04,.02,'frame_dark')
    F.bar(Yf(265.4),y1,2.9,2.97,-.05,.02,'frame_dark')
    for a,b,z0,z1,mt in((268.1,269.5,.35,3.2,'e_magenta'),(274.0,275.4,.4,2.7,'e_blue')): F.quad(Yf(a),Yf(b),z0,z1,mt,-.03,[(0,0),(1,0),(1,1),(0,1)])
    m.build('House_orange_corner',co,'B',props=dict(evidence='observed',note='верхние этажи продолжены по видимому ритму')); m2=MB(); F=Face(m2,(XF,0),(0,1),(1,0))
    for a,b,z0,z1,mt in((274.0,275.6,3.0,3.25,'e_white'),(275.4,275.6,.1,2.8,'e_t_pink'),(267.0,267.25,.5,2.6,'e_blue'),(261.9,262.8,2.02,2.16,'e_panel'),(283.0,283.7,.8,4.6,'e_wincool'),(285.9,287.0,3.9,4.5,'e_wincool')): F.bar(Yf(a),Yf(b),z0,z1,-.08,-.04,mt)
    for az,z in((287.4,3.0),(290.9,3.1),(292.7,3.1)): m2.sphere(F.p(Yf(az),z,-.2),.17,'e_globe',10,6); light('POINT',f'L_globeW_{az}',F.p(Yf(az),z,-.5),40,(.92,.96,1),.15)
    m2.build('Corner_house_lit_signs',sg,'N',props=OBS); light('POINT','L_magW',F.p(Yf(268.8),1.7,-.7),30,(1,.28,.85),.3); light('POINT','L_cyanW',F.p(Yf(274.7),1.7,-.7),22,(.55,.8,1),.3)
    m=MB(); F=Face(m,(0,Yc),(1,0),(0,-1)); x0=-46.2; ops=[];zones=[(x0,XF,0,4.85,'frame_dark')]; gl=[]
    for k in range(7):
        z=Z2+k*FH
        for a,b in((255.85,256.6),(257.9,258.6),(260.0,260.85)): ops.append((Xs(a),Xs(b),z,z+1.9)); gl.append((Xs(a),Xs(b),z,z+1.9))
        zones.append((Xs(258.6),Xs(260.0),z,z+1.9,'panel_beige'))
    F.wall(x0,XF,-.05,top,'brick_orange',zones,ops)
    for a,b,z0,z1 in gl: F.glaz(a,b,z0,z1,(.5,),(.22,),rnd_glass(r,.35),.15)
    for az in(254.2,255.75,257.15,259.0,261.1): x=Xs(az); F.bar(x-.42,x+.42,0,4.85,-.55,.05,'brick_dark')
    F.bar(x0,XF+.1,4.82,4.90,-.06,.02,'metal_grey'); F.bar(x0,XF+.1,5.42,5.52,-.09,0,'metal_dark'); F.bar(x0,XF+.1,top-.05,top+.08,-.12,.3,'metal_dark'); m.poly([(x0,Yc,top),(XF,Yc,top),(XF,y1,top),(x0,y1,top)],'metal_dark'); m.build('House_orange_corner_end',co,'B',props=OBS)
    m=MB(); F=Face(m,(0,43),(1,0),(0,-1)); F.wall(-30.4,-17.2,-.05,27,'brick_dark'); F.loggia(-30.0,-23.5,[(4.9+k*3.16,7.5+k*3.16) for k in range(7)],7,0,glassf=lambda f,i:'e_wincool' if (i==1 and f in(1,3,4)) else 'glass_dark'); m.build('Courtyard_link',co,'B',props=INF)
    # ── Красный дом: фасад y=-28.4, крыло x=-32, торец y=-18.8
    m=MB(); YR=-28.4; rx=lambda az:28.4/math.tan(math.radians(az-56.8)); F=Face(m,(0,YR),(1,0),(0,1)); xl,xr=-32.,36.3; Zr=6.42; top=Zr+3.1*7+.5; ops=[];gl=[]
    for a,b in((97.0,98.6),(100.15,100.8),(106.9,108.8),(117.5,120.0),(122.6,125.25),(136.4,139.7),(142.7,146.0),(158.1,161.4),(172.2,174.8),(177.0,179.5),(181.6,183.8)):
        for k in range(7): z=Zr+k*3.1; q=(rx(b),rx(a),z,z+1.78); ops.append(q); lit={(172.2,2):'e_win',(177.0,2):'glass_curtain',(106.9,3):'glass_curtain'}.get((a,k)); gl.append((*q,lit or rnd_glass(r,.3)))
    logR=[(100.4,104.9,9.15),(110.2,115.8,12.25),(127.5,134.9,9.15),(149.7,157.6,12.25),(163.0,170.8,12.25),(187.8,192.1,9.35)]
    for a,b,_ in logR: ops.append((rx(b),rx(a),5.0,top-.4))
    piers=[]; x=xl+1.0
    G=[(112.0,118.3,'e_lobby'),(122.4,125.6,'glass_blind'),(128.9,132.2,'glass_dark'),(136.6,140.2,'glass_dark'),(144.3,146.6,'glass_dark'),(150.4,153.5,'glass_curtain'),(157.8,161.6,'e_shop'),(165.6,168.4,'glass_blind'),(171.3,178.3,'e_lobby'),(102.5,105.0,'glass_dark'),(107.6,109.2,'glass_curtain'),(97.2,98.4,'e_shop')]
    for a,b,g in G: ops.append((rx(b),rx(a),.25,4.0))
    F.wall(xl,xr,-.05,top,'brick_red',(),ops)
    for a,b,z0,z1,g in gl: F.glaz(a,b,z0,z1,(.5,),(.2,),g,.15,'brick_red')
    for a,b,g in G: F.glaz(rx(b),rx(a),.25,4.0,tuple(np.arange(1,4)/4) if g=='e_lobby' else (.5,),(.30,.62,.82),(lambda i,j,g=g:g if (j!=0 or g=='e_lobby') and not(g=='e_lobby' and j==0 and i%2) else 'glass_dark'),.25,'brick_red')
    def framed(F,u0,u1,z,n=3,litf=None,z_end=top-.4):
        first=True; zz=z-6.2
        while zz<z_end-1:
            a,b=max(zz,5.0),min(zz+6.2,z_end); w=.30; off=.10 if first else -.06; first=False
            for q in((u0-.05+off,u0+w+off),(u1-w+off,u1+.05+off)): F.bar(*q,a,b,-.24,.12,'plaster_white',.01)
            F.bar(u0+w+off,u1-w+off,b-.30,b,-.24,.12,'plaster_white'); F.bar(u0+w+off,u1-w+off,a,a+.30,-.24,.12,'plaster_white')
            fl=[(max(zz+.3,a+.3),zz+3.05),(zz+3.05,b-.3)]; fl=[f for f in fl if f[1]-f[0]>1.2]
            if fl: F.loggia(u0+w+off,u1-w+off,fl,n,0,par=1.0,glassf=lambda f,i,zz=zz:(litf(zz,f,i) if litf else None) or ('glass_curtain' if zz<z-5 else rnd_glass(r,.25)))
            zz+=6.2
    for a,b,z in logR: framed(F,rx(b),rx(a),z,3,(lambda zz,f,i:'e_win' if zz<12 and f==1 and i<3 else None) if a==110.2 else (lambda zz,f,i:'e_bluewin' if zz>9 and f==0 and i==2 and zz<10 else None) if a==100.4 else None)
    F.bar(xl,xr,-.02,.25,-.05,.02,'concrete_side'); F.bar(xl,xr+.05,top-.05,top+.08,-.12,.3,'metal_dark')
    q=np.random.default_rng(3)
    for _ in range(70): u=q.uniform(xl+1,xr-1); z=q.uniform(4.4,top-1); (F.bar(u,u+.25,z,z+.065,-.012,.0,'plaster_white') if not any(o[0]-.3<u<o[1]+.1 and o[2]-.1<z<o[3]+.1 for o in ops) else None) # отдельные светлые кирпичи
    m.poly([(xl,YR,top),(xr,YR,top),(xr,-44,top),(xl,-44,top)],'metal_dark'); Face(m,(xr,YR),(0,-1),(1,0)).wall(0,16,-.05,top,'brick_red'); m.build('House_red_main',co,'B',props=dict(evidence='observed',note='первый этаж виден сквозь решётку; верх продолжен'))
    p=F.p(rx(113),0,0); fairy_curtain('Fairy_curtain_red_house',F,rx(115.4),rx(110.8),12.25-6.2+3.4,12.25-.4,10,34,-.10,'e_mini',.02,.013)
    m=MB(); 
    for az in(112.0,128.1,149.6,183.0,187.0): p=F.p(rx(az),3.0,-.2); m.sphere(p,.15,'e_globe',12,7); light('POINT',f'L_globeR_{az}',F.p(rx(az),3.0,-.45),75,(1,.95,.88),.15)
    c=F.p(rx(130.3),2.3,-.1)
    for a,b in(((-.32,0),(.32,0)),((0,-.32),(0,.32)),((-.32,-.42),(.32,-.42))): m.tube([c+[a[0],0,a[1]],c+[b[0],0,b[1]]],.03,'e_green',6)
    m.build('Red_house_ground_lights',sg,'N',props=OBS)
    light('AREA','L_lobby1',F.p(rx(115),2.2,-.4),160,(.95,.98,1),3.4,aim=(0,1,-.1),sizey=2.6); light('AREA','L_lobby2',F.p(rx(174.8),2.2,-.4),190,(.95,.98,1),4,aim=(0,1,-.1),sizey=2.6)
    m=MB(); F=Face(m,(-32.,0),(0,1),(1,0)); ry=lambda az:32*math.tan(math.radians(az-56.8)); ops=[];gl=[]
    for a,b in((195.45,197.2),(199.2,200.0),(201.35,202.25)):
        for k in range(7): z=Zr+.25+k*3.1; ops.append((ry(a),ry(b),z,z+1.8)); gl.append((*ops[-1],{(201.35,1):'e_wincool',(199.2,1):'glass_curtain'}.get((a,k),rnd_glass(r,.4))))
    for a,b in((195.6,197.1),(199.3,200.0)): ops.append((ry(a),ry(b),.1,3.9))
    F.wall(-28.4,-18.8,-.05,top,'brick_red',(),ops)
    for a,b,z0,z1,g in gl: F.glaz(a,b,z0,z1,(.5,) if b-a>1 else (),(.2,),g,.15,'brick_red')
    for a,b in((195.6,197.1),(199.3,200.0)): F.glaz(ry(a),ry(b),.1,3.9,(),(.65,),'glass_dark',.25,'brick_red')
    F.bar(ry(196.5),ry(197.1),1.6,2.2,.1,.14,'white_paint'); F.bar(-28.4,-18.7,top-.05,top+.08,-.12,.3,'metal_dark')
    DK=lambda zz,f,i:'glass_blind' if (int(zz)+f+i)%5==0 else 'glass_dark'
    F=Face(m,(0,-18.8),(1,0),(0,1)); x0=-47.2; ex=lambda az:18.8/math.tan(math.radians(az-56.8)); F.wall(x0,-32.,-.05,top,'brick_red',((x0,-32,0,4.2,'spandrel'),),((ex(211.1),ex(206.5),4.9,top-.4),(ex(215.0),ex(211.3),4.9,top-.4))); framed(F,ex(211.1),ex(206.5),11.4,5,DK); framed(F,ex(215.0),ex(211.3),8.4,5,DK)
    F.bar(x0,-31.9,4.2,4.5,-.1,.02,'plaster_brown'); F.bar(x0,-31.9,top-.05,top+.08,-.12,.3,'metal_dark')
    for u in np.arange(x0,-32,1.8): F.bar(u-.05,u+.05,0,4.2,-.05,.02,'frame_dark')
    F.quad(ex(206.9),ex(205.9) if False else -32.2,.3,3.6,'glass_dark',-.03); F.quad(ex(213.4),ex(211.6),.4,3.9,'e_shop',-.03,[(0,0),(1,0),(1,1),(0,1)]); m.build('House_red_wing',co,'B',props=OBS)
    m=MB(); F=Face(m,(0,-18.8),(1,0),(0,1)); c=F.p(ex(210.0),3.35,-.5); m.extrude([(1.05*math.cos(t),.26*math.sin(t)) for t in np.linspace(0,2*math.pi,28)[:-1]],c,(1,0,0),(0,0,1),(0,1,0),.12,'e_panel'); F.bar(ex(213.2),ex(212.6),3.2,4.0,-.4,-.3,'e_blue'); m.sphere(F.p(ex(213.9),3.0,-.5),.2,'e_globe',10,6)
    F2=Face(m,(-32.,0),(0,1),(1,0)); 
    for t in np.linspace(0,2*math.pi,12)[:-1]: m.sphere(F2.p(ry(205.9)+.42*math.cos(t),1.95+.38*math.sin(t),-.1),.05,'e_t_blue',6,4)
    m.build('Red_wing_signs',sg,'N',props=OBS); light('POINT','L_ovalsign',c+[0,.8,0],70,(.9,.96,1),.4); light('POINT','L_cyan2',F.p(ex(212.9),3.2,-1.),35,(.35,.8,1),.3); light('POINT','L_blue_ent',F2.p(ry(205.9),1.9,-.5),14,(.25,.3,1),.3)
def far_facade(m,O,U,N,W,floors,z0,fh,r,main='plaster_far',alt='plaster_brown',step=3.3,lit=.035,ground=4.6,shop=True,sg=None,band=None):
    F=Face(m,O,U,N); top=z0+ground+floors*fh; n=max(1,int(W/step)); st=W/n; F.quad(0,W,z0,z0+ground,'spandrel')
    for c in range(n):
        a=c*st; kind=(c*7+int(W))%5; mt=alt if kind in(1,2) else main; F.quad(a,a+st,z0+ground,top,mt)
        for f in range(floors):
            z=z0+ground+f*fh; g=('e_win' if r.random()<.6 else 'e_wincool') if r.random()<lit else ('glass_curtain' if r.random()<.06 else 'glass_dark')
            if kind==2: F.bar(a+.1,a+st-.1,z+.1,z+1.1,-.35,0,'spandrel'); F.quad(a+.1,a+st-.1,z+1.1,z+2.6,g,-.30); F.bar(a+.1,a+st-.1,z+2.6,z+fh+.1,-.35,0,'plaster_far')
            else: F.quad(a+st*.28,a+st*.70,z+.85,z+2.4,g,-.02); F.bar(a+st*.49-.03,a+st*.49+.03,z+.85,z+2.4,-.05,0,'frame_dark'); F.bar(a+st*.26,a+st*.72,z+.78,z+.85,-.07,0,'plaster_far')
    for z in(z0+ground,top-fh*2,top): F.bar(-.1,W+.1,z-.12,z+.22,-.22,0,'plaster_far')
    if shop and sg is not None:
        G=Face(sg,O,U,N)
        for c in range(n):
            a=c*st
            if r.random()<.62: G.quad(a+.3,a+st-.3,z0+.4,z0+2.7,['e_shop','e_shop','e_warm','e_blue','e_magenta','e_lobby'][r.integers(0,6)] if r.random()<.55 else 'glass_blind',-.1,[(0,0),(1,0),(1,1),(0,1)])
            if r.random()<.35: G.quad(a+.5,a+st-.6,z0+3.1,z0+3.6,['e_white','e_warm','e_t_red','e_t_cyan','e_white'][r.integers(0,5)],-.14)
def far_buildings():
    co=C['08_Buildings_Far']; r=np.random.default_rng(21); S=MB()
    def block(name,x0,x1,y0,y1,fl,faces,fh=3.05,**k):
        m=MB(); top=4.6+fl*fh
        for f in faces:
            O,U,N,W={'W':((x0,y1),(0,-1),(-1,0),y1-y0),'E':((x1,y0),(0,1),(1,0),y1-y0),'S':((x0,y0),(1,0),(0,-1),x1-x0),'N':((x1,y1),(-1,0),(0,1),x1-x0)}[f]; far_facade(m,O,U,N,W,fl,0,fh,r,sg=S,**k)
        m.box(((x0+x1)/2,(y0+y1)/2,top/2+.2),(x1-x0-.1,y1-y0-.1,top+.3),'plaster_brown'); m.box(((x0+x1)/2,(y0+y1)/2,top+1.2),((x1-x0)*.3,(y1-y0)*.3,2.2),'plaster_brown'); return m.build(name,co,'F',props=dict(evidence='observed',note='дальний план: этажность и ритм окон по видимым рядам; тыльные стороны не моделированы'))
    # восточная сторона, за улицей
    block('East_tower_L',142.5,184,26.2,43.5,8,'WS'); block('East_tower_R',142.5,184,-37.5,-20.8,8,'WN',lit=.02)
    block('East_block_L_front',150,164,43.5,75,7,'W',main='plaster_brown'); block('East_block_L_corner',110,120,75,101,8,'WS'); block('East_block_L_wing',120,150,75,88,7,'S')
    block('East_block_R_front',150,164,-72,-37.5,7,'W',main='plaster_brown',lit=.05); block('East_block_R_corner',113,136,-96,-66,8,'WN',lit=.02); block('East_far_low',225,245,-12,24,3,'W')
    # запад
    block('West_tower_grey',-90,-66,13,34,9,'ES',ground=5.6,lit=.0); block('West_brick',-143,-90,13.6,30,6,'S',main='plaster_brown',alt='plaster_brown',lit=.0); block('West_end',-175,-143,13,30,6,'S',lit=.0)
    a,b=pol(224.5,165),pol(217,165); u=(b-a)[:2]; W=np.linalg.norm(u); u/=W; nrm=np.array([-u[1],u[0]]); nrm=nrm if np.dot(nrm,-a[:2])>0 else -nrm; m=MB(); far_facade(m,a[:2],u,nrm,W,8,0,3.05,r,lit=.0,shop=False); F=Face(m,a[:2],u,nrm)
    for k in range(6): F.quad(3.2,5.0,8.2+k*3.05,10.2+k*3.05,'e_wincool',-.5)
    m.build('Southwest_far_tower',co,'F',props=OBS)
    a,b=pol(224.8,98),pol(214.2,98); u=(b-a)[:2]; W=np.linalg.norm(u); u/=W; nrm=np.array([-u[1],u[0]]); nrm=nrm if np.dot(nrm,-a[:2])>0 else -nrm; m=MB(); F=Face(m,a[:2],u,nrm); F.quad(0,W,0,9.6,'plaster_brown'); F.bar(0,W,9.3,9.7,-.3,.0,'plaster_far')
    for k in range(8): F.quad(.8+k*2.2,2.0+k*2.2,4.3,7.6,'e_win' if k in(1,3,4) else 'glass_curtain',-.05); F.quad(.8+k*2.2,2.2+k*2.2,.4,2.9,'e_shop' if k%2 else 'e_warm',-.05,[(0,0),(1,0),(1,1),(0,1)])
    m.build('Southwest_gallery',co,'F',props=OBS)
    # павильоны по сторонам площади
    for nm,y0,y1 in(('Pavilion_north',17,62),('Pavilion_south',-52,-14.5)):
        m=MB(); x=71; W=y1-y0; F=Face(m,(x,y1),(0,-1),(-1,0)); F.quad(0,W,0,3.7,'glass_dark'); F.bar(-.6,W+.6,3.65,4.15,-1.2,6,'plaster_white'); F.bar(-.6,W+.6,3.55,3.65,-1.1,6,'metal_dark')
        G=Face(S,(x,y1),(0,-1),(-1,0)); 
        for k in range(int(W/2.3)):
            F.bar(k*2.3-.05,k*2.3+.05,0,3.6,-.08,.02,'frame_dark')
            if r.random()<.5: G.quad(k*2.3+.15,k*2.3+2.1,.5,2.6,['e_shop','e_shop','glass_blind','e_blue','e_warm'][r.integers(0,5)],-.05,[(0,0),(1,0),(1,1),(0,1)])
            if r.random()<.30: G.quad(k*2.3+.3,k*2.3+1.9,2.85,3.2,['e_white','e_t_cyan','e_t_white'][r.integers(0,3)],-.1)
        if nm.endswith('south'):
            for k in range(5): F.bar(-.4+k*.55,-.18+k*.55,0,3.6,-1.1,-.9,'plaster_white'); G.bar(-.15+k*.55,.0+k*.55,.2,3.5,-1.0,-.98,'e_warm')
        m.build(nm,co,'F',props=OBS)
    S.build('Far_shop_lights',co,'N',props=OBS)
POLE={'P46':(46.3,22.4,1,.85),'P18':(18.0,25.3,-1,.75),'P65':(65.1,34.2,-1,.8),'P97':(97.1,16.5,-1,.7),'P215':(214.7,22.6,1,.7),'P260':(260.15,26.9,1,.5),'P267':(267.45,17.6,-1,.65),'P289':(289.1,26.,-1,.6)}
ATT={}
def lamps():
    co=C['09_Lamps']; WARM=(1,.82,.60); NEU=(1,.95,.86)
    def head(m,b,d,tilt=0,mat='e_lamp'):
        R=rotz(math.atan2(d[1],d[0])); m.box(b,(.52,.20,.055),'metal_grey',R=R,bevel=.012); m.box(b-np.array([0,0,.036]),(.44,.16,.022),mat,R=R)
    for n,(az,d,s,arm) in POLE.items():
        b=pol(az,d); t=np.array([-b[1],b[0],0])/d*-1*s; m=MB(); h=5.0; m.tube([(*b[:2],0),(*b[:2],.9),(*b[:2],h)],[.068,.062,.042],'metal_grey',14); m.cyl((*b[:2],.02),.13,.04,'metal_grey',16)
        for k in range(4): a=k*math.pi/2+.4; m.cyl((b[0]+.10*math.cos(a),b[1]+.10*math.sin(a),.05),.012,.03,'metal_steel',6)
        e=np.array([*b[:2],h-.05])+t*arm; m.tube([(*b[:2],h-.05),e],.024,'metal_grey',10); head(m,e+t*.2+[0,0,0],t); m.cyl((*b[:2],4.42),.055,.05,'metal_steel',12); m.box((b[0],b[1],3.7),(.10,.12,.12),'white_paint') if n in('P46','P267') else None
        m.build('Lamp_'+n,co,'S',props=OBS); p=e+t*.2-[0,0,.12]; pw=dict(P97=760,P267=640,P46=640).get(n,600); light('AREA','L_'+n,p,pw*.62,NEU,.42,aim=(0,0,-1),sizey=.18); light('POINT','Lw_'+n,p-[0,0,.03],pw*.26,NEU,.12); ATT[n]=np.array([*b[:2],dict(P215=4.74,P267=4.64,P260=4.62).get(n,4.46)])
    # опора с шкафом и светящимися панелями (азимут 309)
    b=pol(309.0,12.0); t=np.array([-b[1],b[0],0])/12; m=MB(); m.tube([(*b[:2],0),(*b[:2],3.3),(*b[:2],3.35),(*b[:2],4.95)],[.088,.082,.064,.052],'metal_grey',18); m.cyl((*b[:2],.02),.17,.04,'metal_grey',18); R=rotz(math.atan2(t[1],t[0])); nn=-b/12
    m.box(b+nn*.14+[0,0,2.25]+t*.0,(.31,.17,.26),'white_paint',R=R,bevel=.01); m.box(b+nn*.02+[0,0,2.05]+t*.02,(.06,.10,.12),'metal_dark',R=R)
    for z in(3.44,2.90,2.55): m.cyl((*b[:2],z),.094,.03,'metal_steel',18)
    m.box(b+nn*.10+[0,0,4.02],(.165,.06,.58),'e_panel',R=R,bevel=.01); m.box(b+nn*.02-t*.13+[0,0,3.95],(.07,.13,.34),'metal_grey',R=R,bevel=.008); m.box(b+nn*.09+[0,0,4.62]+t*.06,(.09,.05,.25),'e_panel',R=R); m.box(b+nn*.09+[0,0,4.62]-t*.07,(.06,.05,.25),'e_panel',R=R)
    e=np.array([*b[:2],4.86])+t*.10; m.tube([(*b[:2],4.78),e],.03,'metal_grey',10); q=e+t*.16+[0,0,.09]; Rt=rotz(math.atan2(t[1],t[0]))@np.array([[math.cos(.45),0,-math.sin(.45)],[0,1,0],[math.sin(.45),0,math.cos(.45)]]); m.box(q,(.36,.18,.06),'metal_grey',R=Rt,bevel=.012); m.box(q-Rt@np.array([0,0,.04]),(.32,.15,.02),'e_lamp',R=Rt)
    k=[(*b[:2],3.38),(*(b+t*.25)[:2],3.65),(*(b+t*.6)[:2],4.05),(*(b+t*.85)[:2],4.40)]; m.tube(k,.011,'cable',6); m.build('Lamp_P309_service_mast',co,'S',props=OBS); light('AREA','L_P309',q-[0,0,.08],430,NEU,.32,aim=(*(-t[:2]*.0+nn[:2]*.25),-1),sizey=.16); light('POINT','Lw_P309',q-[0,0,.05],130,NEU,.1); light('AREA','L_P309_panel',b+nn*.16+[0,0,4.0],80,(.97,1,.98),.16,aim=nn,sizey=.55); ATT['P309']=np.array([*b[:2],4.44])
    # низкие парковые фонари
    for n,az,d,h in(('P332',332.3,17.1,4.2),):
        b=pol(az,d); m=MB(); m.tube([(*b[:2],0),(*b[:2],h)],[.05,.036],'metal_grey',12); t=np.array([-b[1],b[0],0])/d*-1; m.box(np.array([*b[:2],h])+t*.10,(.34,.15,.05),'metal_grey',R=rotz(math.atan2(t[1],t[0])),bevel=.01); m.box(np.array([*b[:2],h-.035])+t*.12,(.28,.12,.02),'e_lampcool',R=rotz(math.atan2(t[1],t[0]))); m.build('Lamp_'+n,co,'S',props=OBS); light('POINT','L_'+n,np.array([*b[:2],h-.15])+t*.12,420,(.86,.94,1),.1); ATT[n]=np.array([*b[:2],3.78])
    # дальние опоры: двойные парковые и уличные
    for n,az,d,h,dbl,mt in(('P20',20.1,37.8,5.0,1,'e_lamp'),('P39',39.4,45,4.75,1,'e_lamp'),('P80',80.1,50.8,4.6,0,'e_lamp'),('S29',29.2,58,8.0,0,'e_lampcool'),('S45',45.2,52,8.0,1,'e_lampcool'),('S61',61.4,51,8.0,1,'e_lampcool'),('S78',78.6,54,8.0,1,'e_lampcool'),('S17',16.8,60,7.6,0,'e_lampcool'),('W252',252.2,40,5.2,0,'e_lamp'),('W242',242.3,62,5.2,0,'e_lamp'),('W238',238.4,75,5.2,0,'e_lamp'),('W243',243.6,55,5.2,0,'e_lamp'),('W234',234.2,90,6.5,1,'e_lamp'),('W239',239.6,95,6,1,'e_lamp'),('LN64',64.2,36.5,3.7,0,'e_lamp'),('LN294',293.5,24,3.75,0,'e_lampcool')):
        b=pol(az,d); t=np.array([-b[1],b[0],0])/d*-1; m=MB(); m.tube([(*b[:2],0),(*b[:2],h)],[.07,.045],'metal_grey',8)
        if n.startswith('LN'): m.tube([(*b[:2],h-.32),(*b[:2],h)],[.12,.22],mt,12); m.tube([(*b[:2],h),(*b[:2],h+.12)],[.24,.05],'metal_dark',12)
        else:
            for s in((-1,1) if dbl else (1,)): m.tube([(*b[:2],h),np.array([*b[:2],h])+t*s*.6],.025,'metal_grey',6); head(m,np.array([*b[:2],h])+t*s*.8,t,mat=mt)
        m.build('Lamp_far_'+n,co,'N',props=OBS); c=NEU if mt=='e_lamp' else (.82,.92,1); light('POINT','L_far_'+n,(b[0],b[1],h-.35),(1500 if h>7 else 520 if not n.startswith('LN') else 160),c,.25); ATT[n]=np.array([*b[:2],4.4])
def catenary(P0,P1,sag,n):
    t=np.linspace(0,1,n); return P0+(P1-P0)*t[:,None]-np.c_[0*t,0*t,4*sag*t*(1-t)]
def garland(name,P0,P1,fit=None,sag=None,spacing=.52,kind='big',light_every=2):
    """fit=(азимут, угол места): провис подбирается так, чтобы нить прошла через измеренную точку"""
    P0,P1=np.array(P0,float),np.array(P1,float)
    if fit:
        t=np.linspace(.02,.98,400); q=P0+(P1-P0)*t[:,None]; az=(np.degrees(np.arctan2(-q[:,1],q[:,0]))+TH)%360; i=np.argmin(np.abs((az-fit[0]+180)%360-180)); z=H+np.hypot(*q[i,:2])*math.tan(math.radians(fit[1])); sag=max(0.02,(q[i,2]-z)/(4*t[i]*(1-t[i])))
    L=np.linalg.norm(P1-P0)+(8*sag**2)/(3*np.linalg.norm(P1-P0)); P=catenary(P0,P1,sag,max(12,int(L/.8))); m=MB(); m.tube(P,.009 if kind=='big' else .005,'cable',5,False); n=max(2,int(L/spacing)); B=catenary(P0,P1,sag,n+1)[:-1]+(P1-P0)/n/2*np.array([1,1,0]); near=np.hypot(*((P0+P1)/2)[:2])<34; r=np.random.default_rng(abs(hash(name))%9999 if False else sum(map(ord,name)))
    for i,b in enumerate(B):
        if kind=='big':
            if r.random()<.03: m.sphere(b-[0,0,.10],.030,'glass_blind',6,4,1.2); continue # перегоревшие лампы видны в кадрах
            if near: m.tube([b,b-[0,0,.065]],[.014,.018],'cable',6); m.sphere(b-[0,0,.108],.034,'e_bulb',9,6,1.25)
            else: m.sphere(b-[0,0,.10],.11,'e_bulb',6,4)
            if light_every and i%light_every==0: light('POINT',f'LB_{name}_{i}',b-[0,0,.16],(6.2 if near else 14)*light_every*.72,(1,.82,.57),.034,co=coll('20_Garland_lights'))
        else: m.sphere(b-[0,0,.03],.015,'e_mini',5,4)
    m.build('Garland_'+name,C['10_Garlands'],'N',props=dict(evidence='observed',sag_m=round(float(sag),2)))
def garlands():
    A=ATT; A['CORNER']=np.array([-9.0,-8.7,2.86]) # скрытый за навесом конец нити: точка крепления предположена
    for n,a,b,f in(('309-46','P309','P46',(351,10.65)),('18-46','P18','P46',(29,5.9)),('18-20','P18','P20',(19.2,3.75)),('20-39','P20','P39',(31,3.0)),('39-65','P39','P65',(53,2.52)),('39-80','P39','P80',(58,2.25)),('46-97','P46','P97',(63,5.92)),('46-65','P46','P65',(59,4.1)),('65-97','P65','P97',(71.5,3.62)),('80-97','P80','P97',(84.3,2.45)),('97-215a','P97','P215',(178,10.6)),('97-215b','CORNER','P215',(211,7.35)),('215-267','P215','P267',(232,7.55)),('215-260a','P215','P260',(248,6.15)),('215-260b','P215','P260',(242,5.48)),('260-309','P260','P309',(268,5.5)),('267-309','P267','P309',(284,11.45))): garland(n,A[a],A[b],f)
    for n,a,b,f in(('332-309','P332','P309',(326,6.35)),('332-18','P332','P18',(353,4.15)),('309-289','P309','P289',(298.5,7.5)),('289-W','P289',None,(283,5.45))): garland('mini_'+n,A[a]+[0,0,-.0],A[b] if b else np.array([-30.2,19.5,5.2]),f,spacing=.30,kind='mini')
    F=[np.array(p) for p in((97,20.5,4.2),(100,5,4.4),(100,-5,4.4),(96,-18.5,4.2),(80,12,4.3),(80,-13,4.3))]
    for i,(a,b,s) in enumerate(((0,1,1.0),(1,2,.6),(2,3,1.0),(4,1,1.),(2,5,1.),(4,2,1.3),(1,5,1.3),(4,5,1.6))): garland(f'far{i}',F[a],F[b],sag=s,spacing=.7,light_every=6)
    W=[pol(231.8,88,5.2),pol(237.3,92,5.4),pol(234.5,80,4.4),pol(230.8,70,4.4)]
    for i,(a,b) in enumerate(((0,1),(2,1),(3,2),(3,1))): garland(f'west{i}',W[a],W[b],sag=.7,spacing=.6,light_every=6)
def ribbons(P,D,L,W,segs,droop,r,curl=.15):
    """пучок лент: P основания, D направления, L длины, W ширины -> V,F, доля длины"""
    n=len(P); t=np.linspace(0,1,segs+1); side=np.cross(D,r.standard_normal((n,3))); side/=np.linalg.norm(side,axis=1,keepdims=True)+1e-9; bend=r.standard_normal((n,3))*curl; V=[]
    for q in t: c=P+D*(L*q)[:,None]+bend*(L*q*q)[:,None]-np.array([0,0,1.])*(droop*L*q*q)[:,None]; w=(W*(1-.75*q))[:,None]; V+= [c-side*w,c+side*w]
    V=np.stack(V,1).reshape(-1,3); k=2*(segs+1); F=np.concatenate([np.array([2*s,2*s+1,2*s+3,2*s+2])[None]+np.arange(n)[:,None]*k for s in range(segs)]); return V,F,np.tile(np.repeat(t,2),n)
def bush(name,x,y,rx,ry,h,n,c1,c2,seed,upright=.5,w=.008,co=None,rot=0,z0=0.):
    r=np.random.default_rng(seed); a=r.uniform(0,2*np.pi,n); q=r.random(n)**.42; bx=np.c_[np.cos(a)*q*rx*.62,np.sin(a)*q*ry*.62,np.zeros(n)]; tip=np.c_[np.cos(a)*q*rx,np.sin(a)*q*ry,h*np.sqrt(np.clip(1.02-(q*.93)**2.6,.05,1))*r.uniform(.78,1.04,n)]; D=tip-bx+np.c_[r.normal(0,.16*rx,n),r.normal(0,.16*ry,n),0*a]; L=np.linalg.norm(D,axis=1); D/=L[:,None]
    V,F,t=ribbons(bx,D,L,np.full(n,w)*r.uniform(.7,1.4,n),4,np.full(n,.04),r,.14)
    # боковые веточки
    m=n*2; i=r.integers(0,n,m); f=r.uniform(.45,.95,m); P2=bx[i]+D[i]*(L[i]*f)[:,None]; D2=D[i]+r.normal(0,.55,(m,3)); D2/=np.linalg.norm(D2,axis=1,keepdims=True); V2,F2,t2=ribbons(P2,D2,r.uniform(.14,.36,m)*min(1.,h),np.full(m,w*.55),2,np.zeros(m),r,.2)
    mix=np.r_[np.repeat(r.random(n),10),np.repeat(r.random(m),6)][:,None]; col=np.array(c1)*(1-mix)+np.array(c2)*mix; tt=np.r_[t,t2*.3+.7][:,None]; col=col*(.10+.42*tt); V=np.r_[V,V2]; F=np.r_[F,F2+len(bx)*10]; R=rotz(rot); V=V@R.T+[x,y,z0]
    if n>800:
        k=MB(); k.sphere((0,0,h*.30),1.,'soil',14,8,h*.52); q_=np.concatenate(k.v); k.v=[q_*[rx*.66,ry*.66,1]+[0,0,h*.30-h*.30]]; k.build(name+'_core',C['06_Vegetation'],'V',(x,y,z0),rot)
    o=fast(name,V,F,'twig',C['06_Vegetation'],col); o['rib']=[n,10,m,6]; return o
def needles(name,P,D,Lr,w,cols,seed,co=None,droop=.25,segs=2,bake='V'):
    r=np.random.default_rng(seed); n=len(P); V,F,t=ribbons(P,D/np.linalg.norm(D,axis=1,keepdims=True),r.uniform(*Lr,n),np.full(n,w)*r.uniform(.6,1.3,n),segs,np.full(n,droop),r,.12); o=fast(name,V,F,'needle',co or C['06_Vegetation'],np.repeat(cols,2*(segs+1),0)*(.42+.36*t[:,None]),bake); o['rib']=[0,10,n,2*(segs+1)]; return o
def mugo(name,x,y,rx,ry,h,n,seed,c=(.10,.15,.055)):
    r=np.random.default_rng(seed); a=r.uniform(0,2*np.pi,n); e=np.arcsin(r.random(n)); k=r.uniform(.72,1.05,n)*(1+.13*np.sin(a*5+seed)+.1*np.sin(e*9+a*3)); S=np.c_[np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)]; P=S*np.array([rx,ry,h])*k[:,None]+[x,y,0]; needles(name,P,S*[1,1,.8]+r.normal(0,.55,(n,3))+[0,0,.35],(.10,.24),.011,np.array(c)*r.uniform(.45,1.5,(n,1))*(.45+.6*k[:,None]**3),seed,droop=0)
    m=MB(); m.sphere((x,y,0),min(rx,ry)*.78,'soil',12,8,h/min(rx,ry)*.8); o=m.build(name+'_core',C['06_Vegetation'],'V')
def fir(name,x,y,h,rad,n,seed,c=(.06,.115,.055)):
    r=np.random.default_rng(seed); t=1-np.sqrt(r.random(n)); a=r.uniform(0,2*np.pi,n); lay=np.floor(t*14)/14; t=lay+.05*r.random(n); u=r.uniform(.15,1,n)**.7; R_=rad*(1-t)*(1+.22*np.sin(a*3+lay*40)); P=np.c_[x+np.cos(a)*R_*u,y+np.sin(a)*R_*u,.25+t*(h-.25)-.28*u*(1-t)]; D=np.c_[np.cos(a),np.sin(a),-.15+0*a]+r.normal(0,.4,(n,3)); needles(name,P,D,(.12,.30),.016,np.array(c)*r.uniform(.4,1.6,(n,1))*(.35+.8*u[:,None]),seed); m=MB(); m.tube([(x,y,0),(x,y,h)],[.07,.01],'bark',7); m.build(name+'_trunk',C['06_Vegetation'],'V')
def bare_tree(name,x,y,h,seed,stakes=False,lean=0):
    r=np.random.default_rng(seed); m=MB(); 
    def grow(p,d,L,rad,lev):
        k=4; P=[p]; q=p.copy(); dd=d.copy()
        for _ in range(k): dd=dd+r.normal(0,.10,3); dd/=np.linalg.norm(dd); q=q+dd*L/k; P.append(q.copy())
        m.tube(P,np.linspace(rad,rad*.55,k+1),'bark',6 if lev<2 else 4,False)
        if lev<4:
            for _ in range([5,3,3,2][lev]):
                f=r.uniform(.35,1); i=min(int(f*k),k-1); nd=dd+r.normal(0,.55,3)+[0,0,.35]; nd/=np.linalg.norm(nd); grow(P[i]+(P[i+1]-P[i])*(f*k-i),nd,L*r.uniform(.42,.68),rad*.5,lev+1)
    grow(np.array([x,y,0.]),np.array([lean,0,1.]),h*.55,.035+.005*h,0)
    if stakes:
        for a in(.3,2.4,4.5): m.tube([(x+.42*math.cos(a),y+.42*math.sin(a),0),(x+.40*math.cos(a),y+.40*math.sin(a),1.95)],.035,'wood_light',8)
        for a,b in((.3,2.4),(2.4,4.5),(4.5,.3)): m.tube([(x+.41*math.cos(a),y+.41*math.sin(a),1.82),(x+.41*math.cos(b),y+.41*math.sin(b),1.82)],.028,'wood_light',6)
    m.build(name,C['06_Vegetation'],'V',props=OBS)
def vegetation():
    R1,R2=(.235,.165,.125),(.36,.275,.205); D1,D2=(.14,.088,.072),(.23,.145,.11); T1,T2=(.24,.19,.11),(.42,.34,.20); G1,G2=(.12,.13,.05),(.26,.25,.10)
    bush('Bush_east_round',17.1,12.6,1.95,1.75,1.65,2600,R1,R2,1); bush('Bush_avenue_L',22.9,4.35,1.55,1.75,1.95,2400,R1,(.30,.19,.14),2); bush('Bush_avenue_L2',25.6,5.0,1.5,1.3,1.6,1200,R1,R2,3); bush('Bush_avenue_R',32.3,-7.9,2.4,1.35,1.55,1700,D1,D2,4); bush('Bush_avenue_R2',36.5,-7.6,2.,1.3,1.5,900,D1,D2,5)
    for i,(x,y) in enumerate(((21.8,-7.85),(21.4,-9.3),(20.8,-10.8),(23.4,-8.6),(25.5,-8.4))): bush(f'Hedge_south_{i}',x,y,.95,.95,.92,900,D1,R2,10+i,w=.007)
    for i,(x,y) in enumerate(((25.5,-12.5),(24.3,-14.5),(22.6,-16.2),(27.8,-10.8),(20.6,-17.6),(30.5,-10.5))): bush(f'Tall_grass_south_{i}',x,y,1.5,1.3,1.95,700,G1,T2,20+i,w=.009)
    bush('Fern_yellow',29.8,-5.75,.7,.5,1.2,330,T1,T2,30,w=.012); bush('Ornamental_grass_far',47.6,-1.6,1.3,1.3,.85,500,(.45,.36,.16),(.62,.50,.26),31,w=.012); bush('Shrub_far_thin',44.5,.6,.5,.5,1.0,120,D1,D2,32)
    for i,(x,y) in enumerate(((-33.2,9.6),(-31.6,10.1),(-29.8,10.5),(-28.0,10.9),(-26.2,11.2),(-24.6,11.5))): bush(f'Shrub_west_{i}',x,y,1.25,1.0,1.5,900,(.21,.095,.075),(.31,.17,.12),40+i)
    for i,(x,y) in enumerate(((-17.9,9.6),(-16.6,10.1),(-15.3,10.6),(-14.0,11.0),(-19.3,10.4))): bush(f'Shrub_racks_{i}',x,y,.95,.8,1.12,900,(.20,.09,.075),(.30,.17,.12),50+i)
    for i,(x,y) in enumerate(((-12.4,12.4),(-10.9,12.6),(-9.4,12.9),(-7.9,13.2),(-11.8,14.2),(-9.6,14.6),(-7.5,14.8))): bush(f'Spirea_north_{i}',x,y,1.15,.9,1.85,900,(.20,.13,.085),(.36,.26,.17),60+i)
    for i,(x,y) in enumerate(((-12.3,10.5),(-11.0,10.9),(-9.6,11.3))): mugo(f'Low_hedge_north_{i}',x,y,.8,.55,.55,1500,70+i,(.07,.085,.035))
    for i,(x,y,a,b,h) in enumerate(((-7.0,11.75,.95,.75,1.35),(-5.75,12.05,1.0,.8,1.5),(-4.5,12.4,.95,.8,1.35),(-3.1,12.35,.85,.8,1.12),(-2.75,13.6,.95,.9,1.2),(-4.4,13.9,1.2,.9,1.45))): mugo(f'Mugo_pine_{i}',x,y,a,b,h,5200,80+i,(.105,.155,.055) if i<3 else (.06,.095,.045))
    for i,x in enumerate(np.arange(2.0,14.2,1.35)): bush(f'Hedge_shopfront_{i}',x,22.2,.95,.75,1.22,560,G1,(.33,.29,.17),100+i,w=.008)
    bush('Shrub_shop_left',-2.9,20.6,1.2,.9,1.0,600,D1,R2,120)
    fir('Fir_west',-17.7,13.2,4.3,1.35,7500,130); fir('Fir_east_1',30.5,8.9,3.6,1.2,4200,131); fir('Fir_east_2',31.2,12.4,3.1,1.1,3600,132); fir('Fir_east_3',34.0,10.8,3.2,1.2,3600,133)
    for i,(x,y) in enumerate(((32,16),(35,14.2),(38,12.4),(40,17),(43,15))): bush(f'Shrub_east_{i}',x,y,1.7,1.4,1.35,500,D1,R1,140+i,w=.012)
    for i,y in enumerate(np.arange(-8.5,8.2,1.9)): mugo(f'Planter_green_{i}',-36.2,y,.95,1.15,1.1,1500,150+i,(.05,.08,.035)); 
    for i in range(9): o=bpy.data.objects[f'Planter_green_{i}']; o.location.z=1.45; bpy.data.objects[f'Planter_green_{i}_core'].location.z=1.45
    for i,(x,y,h) in enumerate(((25.9,-8.0,6.2),(26.9,-9.9,6.6))): bare_tree(f'Staked_tree_{i}',x,y,h,170+i,True)
    for i,(x,y,h) in enumerate(((-1.2,-14.2,5.6),(-5.1,-13.9,5.8),(-9.6,-15.1,5.2),(3.6,-14.8,5.0),(-25.7,-15.2,5.0),(-11.2,18.6,4.6),(-4.9,17.4,5.0),(5.6,22.0,3.8))): bare_tree(f'Bare_tree_{i}',x,y,h,180+i)
    b=pol(216.2,27.3); bare_tree('Sapling_wrapped',b[0],b[1],3.6,200); m=MB(); m.cyl((b[0],b[1],.05),.40,.10,'white_paint',24)
    for a in(0,2.1,4.2): m.tube([(b[0]+.16*math.cos(a),b[1]+.16*math.sin(a),.1),(b[0]+.14*math.cos(a),b[1]+.14*math.sin(a),1.12)],.028,'wood_light',8)
    m.build('Sapling_base',C['05_Furniture'],'S',props=OBS)
    for i,(x,y) in enumerate(((-29.6,-24.5),(-29.3,-22.2),(-27.5,-15.4),(-25.6,-13.6))): bush(f'Shrub_red_wing_{i}',x,y,1.2,.9,1.05,420,D1,D2,210+i,w=.010)
    # пучки сухой травы за решёткой
    for i,x in enumerate(np.arange(-7.6,19,1.55)): bush(f'Dry_grass_lattice_{i}',x,-10.4-(i%3)*.9,.85,.6,.85,300,G1,T2,230+i,w=.007)
def christmas_tree():
    co=C['11_ChristmasTree']; r=np.random.default_rng(50); x,y,_=pol(227.6,24.0); u=np.array([-math.sin(math.radians(5.2)),math.cos(math.radians(5.2))]); rot=math.radians(4.0)
    prof=np.array([(1.12,1.55),(1.55,1.92),(2.1,2.08),(2.7,1.98),(3.3,1.78),(4.0,1.62),(5.0,1.38),(6.0,1.18),(7.0,.98),(8.0,.68),(9.0,.36),(9.7,.10)]); Rz=lambda z:np.interp(z,prof[:,0],prof[:,1]); n=30000
    z=1.12+(9.7-1.12)*(1-np.sqrt(r.random(n)*.985)); a=r.uniform(0,2*np.pi,n); k=r.uniform(.80,1.05,n); R_=Rz(z)*k*(1+.05*np.sin(a*7+z*3)); P=np.c_[x+np.cos(a)*R_,y+np.sin(a)*R_,z]; D=np.c_[np.cos(a),np.sin(a),.12+0*a]+r.normal(0,.5,(n,3)); needles('Christmas_tree_branches',P,D,(.10,.24),.017,np.array([.095,.175,.075])*r.uniform(.4,1.6,(n,1))*(.4+.7*(k[:,None]-.8)/.25),51,co,.1)
    m=MB(); q=[(x,y,p[0]) for p in prof]; m.tube(q,prof[:,1]*.84,'soil',28); m.build('Christmas_tree_core',co,'V',props=OBS)
    m=MB(); bands=[(8.35,9.2,dict(blue=.75,white=.25),90),(7.4,8.35,dict(red=.35,white=.4,pink=.25),110),(6.6,7.4,dict(green=.35,cyan=.35,white=.3),130),(5.9,6.6,dict(green=.3,white=.4,red=.3),90),(5.3,5.9,dict(green=.4,amber=.3,white=.3),45),(4.95,5.6,dict(red=.45,pink=.2,green=.25,white=.1),130),(4.55,5.0,dict(blue=.85,white=.15),110),(3.6,4.4,dict(green=.55,white=.3,amber=.15),190),(3.0,3.65,dict(blue=.8,cyan=.1,white=.1),230),(2.2,3.05,dict(white=.35,red=.3,amber=.35),200),(1.3,2.3,dict(red=.4,amber=.35,white=.25),260)]
    for z0,z1,cs,nb in bands:
        cols=r.choice(list(cs),nb,p=np.array(list(cs.values()))/sum(cs.values()))
        for c in cols: z_=r.uniform(z0,z1); a_=r.uniform(0,2*np.pi); R0=Rz(z_)*1.07+.02; m.sphere((x+R0*math.cos(a_),y+R0*math.sin(a_),z_),.0135,'e_t_'+c,4,2)
    m.build('Christmas_tree_lights',co,'N',props=OBS)
    for z_,c,p in((9.0,(.2,.25,1),10),(7.8,(1,.6,.6),10),(6.9,(.5,1,.8),12),(5.3,(1,.4,.4),14),(4.7,(.25,.3,1),14),(4.0,(.4,1,.5),18),(3.3,(.15,.2,1),28),(2.4,(1,.7,.5),20),(1.7,(1,.55,.35),16)):
        for k in range(3): a_=k*2.1+z_; light('POINT',f'L_tree_{z_}_{k}',(x+(Rz(z_)+.35)*math.cos(a_),y+(Rz(z_)+.35)*math.sin(a_),z_),p,c,.2)
    # звезда: объёмный контур из трубок
    m=MB(); c=np.array([x,y,10.32]); vx=np.array([math.sin(math.radians(227.6-TH)),math.cos(math.radians(227.6-TH)),0]); st=[]
    for k in range(10): R0=.47 if k%2==0 else .195; a_=math.pi/2+k*math.pi/5; st.append(c+vx*R0*math.cos(a_)+[0,0,R0*math.sin(a_)])
    nf=np.array([-c[0],-c[1],0])/np.hypot(c[0],c[1])
    for o in(-.05,.05): m.tube([p+nf*o for p in st+[st[0]]],.021,'e_star',6,False)
    for p in st: m.tube([c+nf*.09,p],.010,'e_starcore',5,False)
    m.tube([(x,y,9.5),(x,y,9.95)],.025,'metal_dark',6); m.build('Christmas_tree_star',co,'N',props=OBS); light('POINT','L_star',c+nf*.4,55,(1,.12,.2),.3)
    # короб с принтом подарков
    m=MB(); w,h=2.38,1.12; R=rotz(rot)
    for k in range(4):
        Q=R@rotz(k*math.pi/2); a_=[Q@np.array([w/2,s*w/2,z])+[x,y,0] for s,z in((-1,.02),(1,.02),(1,h),(-1,h))]; m.poly(a_,'gifts',[(0,0),(1,0),(1,1),(0,1)])
        m.box(Q@np.array([w/2,w/2,h/2])+[x,y,0],(.05,.05,h),'white_paint',R=Q); m.box(Q@np.array([w/2,0,h])+[x,y,0],(.05,w,.05),'white_paint',R=Q); m.box(Q@np.array([w/2,0,.05])+[x,y,0],(.055,w,.10),'white_paint',R=Q)
    m.build('Christmas_tree_box',co,'S',props=dict(evidence='observed',note='принт коробки восстановлен по цвету и форме'))
    light('POINT','L_box',(x+.0,y,.55),26,(1,.95,.88),.3)
def street():
    co=C['13_Street']
    # подпорная стенка-вазон: крупные бетонные блоки в четыре ряда
    m=MB(); r=np.random.default_rng(60); x0=-34.95
    for j in range(4):
        y=-9.0+(j%2)*.6
        while y<7.35:
            L=min(2.4,7.4-y); m.box((x0,y+L/2,.19+j*.385),(.42,L-.008,.378),'concrete_side',bevel=.006); y+=2.4
    m.box((x0,-.8,1.545),(.50,16.4,.05),'concrete_lid',bevel=.01)
    for j in range(4): m.box((-36.6,7.2,.19+j*.385),(3.0,.4,.373),'concrete',bevel=.012)
    m.poly([(x0,-9,1.40),(-37.6,-9,1.40),(-37.6,7.3,1.40),(x0,7.3,1.40)],'soil'); m.build('Retaining_planter',co,'S',props=OBS)
    def car(name,p,rot,van=False,paint='car_paint'):
        m=MB(); L,W,Hh=(4.9,1.9,1.95) if van else (4.4,1.75,1.42)
        body=[(-L/2,.35),(-L/2,1.0),(-L/2+.05,Hh-.1),(-L/2+.3,Hh),(L/2-1.55,Hh),(L/2-.75,1.12),(L/2-.08,.92),(L/2,.35)] if van else [(-L/2,.32),(-L/2,.85),(-L/2+.35,.98),(-L/2+1.0,Hh),(L/2-1.9,Hh),(L/2-1.1,.95),(L/2-.1,.78),(L/2,.32)]
        m.extrude(body,(0,-W/2,0),(1,0,0),(0,0,1),(0,1,0),W,paint); gl=[(-L/2+.4,1.12),(-L/2+.42,Hh-.16),(L/2-1.62,Hh-.16),(L/2-1.0,1.12)] if van else [(-L/2+.75,.98),(-L/2+1.1,Hh-.07),(L/2-1.95,Hh-.07),(L/2-1.35,.98)]
        for s in(-1,1): m.extrude(gl,(0,s*(W/2+.004)-(.004 if s>0 else 0),0),(1,0,0),(0,0,1),(0,1,0),.004,'glass_dark')
        for u in(-L/2+.85,L/2-.85):
            for s in(-1,1): m.cyl((u,s*(W/2-.08),.32),.32,.2,'rubber',18,axis=1); m.cyl((u,s*(W/2+.03),.32),.19,.02,'metal_steel',12,axis=1)
        m.build(name,co,'F',p,rot,props=dict(evidence='observed',note='марка и номер не воспроизводятся'))
    p=pol(219.6,44); car('Parked_van',(p[0],p[1],-.04),math.radians(-(219.6-TH)+90),True); p=pol(215.9,43); car('Parked_car_dark',(p[0],p[1],-.04),math.radians(-(216-TH)+96),False,'car_dark')
    for i,(az,d,c) in enumerate(((31.8,63,'car_dark'),(36,64,'car_paint'),(27.5,62,'car_dark'),(47.5,60,'car_dark'),(70,62,'car_dark'),(66.6,61,'car_dark'))): p=pol(az,d); car(f'Street_car_{i}',(p[0],p[1],-.03),math.pi/2+(i%2)*math.pi,False,c)
    # дорожные знаки, светодиодные ёлочки, звёзды на столбах
    m=MB()
    for az,d,h in((26.4,50,2.6),(32.3,50,2.5),(33.2,50,2.9),(84.6,46,2.3)): p=pol(az,d); m.tube([(*p[:2],0),(*p[:2],h+.3)],.03,'metal_grey',6); f=-p/d; m.tube([(*(p+f*.04)[:2],h),(*(p+f*.06)[:2],h)],.33,'sign_atelier' if False else 'metal_grey',18)
    m.build('Road_signs',co,'F',props=dict(evidence='observed',note='содержание знаков неразборчиво'))
    m=MB()
    for az,d,z0,h,c in((23.3,55,1.9,2.0,'green'),(18.2,48,1.9,1.5,'green'),(45.4,52,2.2,1.6,'green')):
        p=pol(az,d); 
        for k in range(26):
            t=k/26; a=k*2.4; m.sphere((p[0]+.55*(1-t)*math.cos(a),p[1]+.55*(1-t)*math.sin(a),z0+h*t),.075,'e_t_'+c,5,4)
        light('POINT',f'L_ledtree_{az}',(p[0]-1,p[1],z0+.7),40,(.15,1,.55),.4)
    for az,d,z,c in((51.6,62,4.7,'blue'),(41.0,58,1.7,'pink'),(23.0,60,1.1,'red'),(54.2,99,5.4,'red')):
        p=pol(az,d)
        for k in range(10): R0=.5 if k%2 else .22; a=k*math.pi/5; t=np.array([-p[1],p[0],0])/d; m.sphere(p+t*R0*math.cos(a)+[0,0,z+R0*math.sin(a)],.09,'e_t_'+c,5,4)
    m.build('Street_LED_figures',C['10_Garlands'],'N',props=OBS)
    m=MB(); 
    for k in range(14): m.box((48+0,-18+k*2.2,.55),(.05,.05,1.1),'metal_grey')
    m.box((48,-9.0,1.05),(.04,18,.04),'metal_grey'); m.box((48,-9.0,.6),(.03,18,.03),'metal_grey'); m.build('Street_railing',co,'F',props=OBS); slat_bin('Bin_avenue_end',45.4,-.3,.85,'wood_dark',0,False)
def cameras_world():
    w=bpy.data.worlds.new('Night_sky'); sc.world=w; w.use_nodes=True; N,L=w.node_tree.nodes,w.node_tree.links; bg=N['Background']; tc=N.new('ShaderNodeTexCoord'); sp=N.new('ShaderNodeSeparateXYZ'); cr=N.new('ShaderNodeValToRGB'); L.new(tc.outputs['Generated'],sp.inputs[0]); L.new(sp.outputs[2],cr.inputs[0]); e=cr.color_ramp.elements; e[0].position=0.; e[0].color=(.027,.0215,.0190,1); e[1].position=.55; e[1].color=(.0095,.0078,.0080,1); L.new(cr.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.
    # свечение городского неба: на фасадах и земле ярче, чем виден сам фон (телефон вытягивает тени)
    lp=N.new('ShaderNodeLightPath'); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); mx.inputs[6].default_value=(.060,.055,.052,1); L.new(cr.outputs[0],mx.inputs[7]); L.new(mx.outputs[2],bg.inputs[0])
    for i,(x,y,z,pw) in enumerate(((112,36,12,4600),(112,-32,12,4600),(92,62,11,3400),(92,-56,11,3400),(128,2,10,2600),(-58,2,9,1300),(-105,4,9,1800),(-62,-60,12,2800),(17,-17,7,520),(-14,-17,7,520))): light('POINT',f'L_city_{i}',(x,y,z),pw,(1,.90,.78),1.5)
    from mathutils import Matrix
    cal=json.load(open(os.path.join(ROOT,'blender','camera_calibration.json'))); th=math.radians(TH); T=np.array([[math.sin(th),math.cos(th),0],[-math.cos(th),math.sin(th),0],[0,0,1]])
    def cam(name,loc,M=None,look=None,lens=None,f=None):
        d=bpy.data.cameras.new(name); d.sensor_width=36; d.lens=lens or f*36/1280; d.clip_start=.05; d.clip_end=600; o=bpy.data.objects.new(name,d); C['21_Cameras'].objects.link(o)
        if M is not None: m=np.eye(4); m[:3,:3]=M; m[:3,3]=loc; o.matrix_world=Matrix(m.tolist())
        else:
            from mathutils import Vector
            o.location=loc; o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        return o
    for k,Rm in cal['frames'].items(): R=T@np.array(Rm); cam('REF_'+k,(0,0,H),np.stack([R[:,0],-R[:,1],-R[:,2]],1),f=cal['f_px'])
    cam('VIEW_1_overview',(-9.6,-3.4,2.55),look=(7.5,1.5,1.55),lens=21); cam('VIEW_2_canopy',(7.6,-3.05,1.62),look=(-5.4,-6.9,1.38),lens=25); cam('VIEW_3_closeup',(-.35,-5.55,1.22),look=(-4.6,-8.0,.92),lens=33)
    sc.camera=bpy.data.objects['VIEW_1_overview']; sc.render.engine='CYCLES'; sc.render.resolution_x,sc.render.resolution_y=2560,1440; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.cycles.use_light_tree=True; sc.cycles.max_bounces=5; sc.cycles.diffuse_bounces=3; sc.cycles.glossy_bounces=3; sc.cycles.sample_clamp_indirect=4; sc.cycles.samples=160; sc.cycles.use_denoising=True
