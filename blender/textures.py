"""Процедурные PBR-текстуры сцены (numpy). Ни одного пикселя исходного видео здесь нет.
Запуск: python3 blender/textures.py [имена частей]"""
import numpy as np, cv2, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT=os.path.join(os.path.dirname(__file__),'..','textures'); os.makedirs(OUT,exist_ok=True)
rng=np.random.default_rng(24)
def noise(h,w,sx,sy,seed=0,octs=4,pers=.5):
    """бесшовный фрактальный шум через фильтрацию в частотной области"""
    r=np.random.default_rng(seed); out=np.zeros((h,w),np.float32); a=1
    fy=np.fft.fftfreq(h)[:,None]; fx=np.fft.rfftfreq(w)[None]
    for o in range(octs):
        n=np.fft.rfft2(r.standard_normal((h,w)))
        k=np.exp(-2*np.pi**2*((fx*sx/2**o)**2+(fy*sy/2**o)**2))
        v=np.fft.irfft2(n*k,(h,w)); out+=a*(v/v.std()); a*=pers
    return out/out.std()
def normal(h,s):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*s
    n=np.dstack([-dx,dy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    return ((n*.5+.5)*255).round().astype(np.uint8)
def save(name,a):
    a=np.asarray(a); 
    if a.dtype!=np.uint8: a=(a.clip(0,1)*255).round().astype(np.uint8)
    Image.fromarray(a).save(f'{OUT}/{name}.png',compress_level=4)
def pbr(name,alb,h,ns,rough,metal=0.):
    save(name+'_albedo',alb); save(name+'_normal',normal(h.astype(np.float32),ns))
    r=np.broadcast_to(rough,h.shape); save(name+'_orm',np.dstack([np.ones_like(h),r,np.full_like(h,metal)]))
g3=lambda x,c:np.dstack([x*c[0],x*c[1],x*c[2]])
N=1024
def wood():
    # волокно вдоль U, тайл 1.2 x 0.6 м
    f=noise(N,N,90,2.2,1,4); warp=noise(N,N,160,60,2,2); y=np.arange(N)[:,None]/N
    ring=np.sin((y*22+warp*.55)*2*np.pi)*.5+.5
    t=.84+.038*f+.055*(ring-.5)
    r=np.random.default_rng(5)
    for _ in range(9): # сучки
        cx,cy=r.integers(0,N,2); X,Y=np.meshgrid(np.arange(N),np.arange(N)); dx=(X-cx+N//2)%N-N//2; dy=(Y-cy+N//2)%N-N//2
        d=np.sqrt((dx/2.1)**2+dy**2); s=r.uniform(7,14); t-=.20*np.exp(-(d/s)**2); t+=.05*np.sin(d/2.3)*np.exp(-(d/(s*2.6))**2)
    crack=(noise(N,N,120,1.3,8,2)>2.35); t=np.where(crack,t*.78,t)
    alb=g3(t,(1.,.94,.86)); pbr('wood',alb,f*.5+ring-1.6*crack,1.1,(.56+.07*f+.1*crack).clip(.3,.9))
def brick(name,rows,cols,base,var,mortar,mc,ns,rough,seed,gloss=0):
    r=np.random.default_rng(seed); bh=N//rows; bw=N/cols; X,Y=np.meshgrid(np.arange(N),np.arange(N))
    row=Y//bh; off=np.where(row%2==0,0,.5) if cols<6 else r.random(rows)[row]
    u=(X/bw+off)%cols; col=np.floor(u).astype(int); fu=(u-col)*bw; fv=(Y%bh).astype(float)
    m=mortar; e=np.minimum(np.minimum(fu,bw-fu),np.minimum(fv,bh-fv)); e+=noise(N,N,3,3,seed+1,2)*.35
    mask=np.clip((e-m/2)/1.6,0,1)
    tone=r.normal(1,var,(rows,cols))[row,col]; hue=r.normal(0,var*.35,(rows,cols))[row,col]
    n=noise(N,N,9,5,seed+2,4); alb=np.dstack([base[0]*(tone+hue),base[1]*tone,base[2]*(tone-hue)])*(1+.07*n)[...,None]
    mo=g3(1+.09*noise(N,N,4,4,seed+3),mc); alb=alb*mask[...,None]+mo*(1-mask[...,None])
    h=mask*3+n*.22*mask+r.normal(0,.35,(rows,cols))[row,col]*mask
    ro=(rough+.05*n-gloss*r.random((rows,cols))[row,col])*mask+.93*(1-mask)
    pbr(name,alb,h,ns,ro.clip(.18,1))
def concrete():
    a=noise(N,N,120,120,31,5,.6); b=noise(N,N,2,2,32,2); pores=noise(N,N,2.6,2.6,33,1)>2.7
    t=.78+.05*a+.025*b; t=np.where(pores,t*.72,t); pbr('concrete',g3(t,(1,.985,.95)),a*.35+b*.25-2.2*pores,.7,(.66+.06*a+.03*b).clip(.3,.95))
def paver():
    b=noise(N,N,1.6,1.6,41,2); a=noise(N,N,40,40,42,4); agg=noise(N,N,3,3,43,2)
    t=.86+.045*b+.05*a-.12*(agg>2.0)+.08*(agg<-2.2); pbr('paver',g3(t,(1,.99,.965)),b*.6+agg*.8,.75,(.62+.05*a+.06*b).clip(.3,.95))
def asphalt():
    b=noise(N,N,2.2,2.2,51,2); a=noise(N,N,110,110,52,5,.6)
    t=.70+.12*b+.07*a; pbr('asphalt',g3(t,(1,1,1)),b+.4*a,1.2,(.60+.07*a+.06*b).clip(.25,.95))
def grass():
    a=noise(N,N,60,60,61,4); b=noise(N,N,1.4,5,62,2); c=noise(N,N,5,1.4,63,2); f=np.maximum(b,c)
    t=.55+.16*f+.08*a; br=noise(N,N,30,30,64,3)>1.1; alb=np.where(br[...,None],g3(t,(.95,.78,.5)),g3(t,(.62,.86,.42))); pbr('grass',alb,f,1.6,np.full((N,N),.92))
def metal():
    b=noise(N,N,1.2,1.2,71,2); a=noise(N,N,70,70,72,3); pbr('powder',g3(.93+.02*a+.012*b,(1,1,1)),b,.35,(.50+.03*a).clip(.2,.9))
def glasscurtain():
    # занавес: вертикальные складки, тайл 1x1
    x=np.arange(512)/512; r=np.random.default_rng(81)
    f=sum(r.uniform(.3,1)*np.sin(2*np.pi*(k*x+r.random())) for k in (5,9,13,21,34)); f=(f-f.min())/(f.max()-f.min())
    y=np.linspace(0,1,512)[:,None]; t=(.74+.26*f)[None]*(1-.18*y); save('curtain_albedo',g3(t,(1,.96,.88)))
def outer_pavers():
    """тайл дальнего мощения — тот же алгоритм раскладки, что и геометрия"""
    U=64; px=32; S=U*px; alb=np.zeros((S,S,3),np.float32); h=np.zeros((S,S),np.float32); r=np.random.default_rng(91)
    for c in range(U):
        s=0
        while s<U:
            L=min(int(r.choice([1,2,3],p=[.40,.42,.18])),U-s); dark=r.random()<(.42 if L<3 else .2)
            base=np.array([.085,.075,.066]) if dark else np.array([.46,.435,.385]); base=base*r.normal(1,.09)
            y0,y1=s*px,(s+L)*px; x0,x1=c*px,(c+1)*px; H,W=y1-y0,px
            yy,xx=np.mgrid[0:H,0:W]; e=np.minimum(np.minimum(xx,W-1-xx),np.minimum(yy,H-1-yy)); m=np.clip((e-.6)/2.2,0,1)
            alb[y0:y1,x0:x1]=base*m[...,None]+np.array([.05,.045,.04])*(1-m[...,None]); h[y0:y1,x0:x1]=m*2+r.normal(0,.12)*xx/W+r.normal(0,.12)*yy/H; s+=L
    n=noise(S,S,2,2,92,2); alb*=(1+.06*n)[...,None]; srgb=np.where(alb<.0031308,alb*12.92,1.055*np.maximum(alb,1e-6)**(1/2.4)-.055)
    pbr('paving_far',srgb,h+n*.05,.9,(.6+.05*n).clip(.3,.95))
def font(sz,bold=True):
    for p in (['/System/Library/Fonts/Supplemental/Arial Bold.ttf'] if bold else [])+['/System/Library/Fonts/Supplemental/Arial.ttf']:
        if os.path.exists(p): return ImageFont.truetype(p,sz)
def rules_board():
    # Читаем только заголовок; основной текст в видео неразборчив — передан штрихами, а не выдуманными словами
    W,H=560,960; im=Image.new('RGB',(W,H),(34,33,32)); d=ImageDraw.Draw(im)
    d.rectangle((18,14,470,20),fill=(150,148,142)); d.text((18,34),'ПРАВИЛА ПОВЕДЕНИЯ',font=font(41),fill=(226,224,216)); d.text((18,82),'У ФОНТАНА',font=font(41),fill=(226,224,216))
    r=np.random.default_rng(3); y=172
    for n in (3,1,4,3,3,2,3,2):
        for k in range(n):
            x=18; end=r.integers(420,540) if k<n-1 else r.integers(180,420)
            while x<end: w=int(r.integers(14,64)); d.rectangle((x,y,min(x+w,end),y+9),fill=(188,186,178)); x+=w+9
            y+=24
        y+=22
    im.save(f'{OUT}/sign_rules.png')
def sign(name,W,H,draw,blur=2.5):
    im=Image.new('RGB',(W,H),(0,0,0)); d=ImageDraw.Draw(im); draw(d); gl=im.filter(ImageFilter.GaussianBlur(blur*4)); a=np.maximum(np.asarray(im.filter(ImageFilter.GaussianBlur(.8))),(np.asarray(gl)*.55)).astype(np.uint8)
    Image.fromarray(a).save(f'{OUT}/sign_{name}.png')
def signs():
    def market(d):
        d.text((14,20),'Я',font=font(84),fill=(255,60,70)); d.polygon([(100,104),(140,22),(196,104)],fill=(255,150,20)); d.text((205,22),'Маркет',font=font(80),fill=(255,255,255))
    sign('market',560,128,market)
    sign('atelier',420,96,lambda d:d.text((20,14),'АТЕЛЬЕ',font=font(66),fill=(210,205,195)))
    def veg(d):
        for i,(x,y) in enumerate([(170,40),(215,26),(260,40),(195,66),(238,66)]): d.ellipse((x-24,y-22,x+24,y+22),fill=(230,60,45))
        d.text((14,98),'Овощная',font=font(88),fill=(20,235,80))
        r=np.random.default_rng(6); x=92 # вторая строка в видео неразборчива: штрихи вместо выдуманного слова
        for w in (44,38,50,40,46): d.rounded_rectangle((x,206,x+12,270),4,fill=(20,220,70)); d.rounded_rectangle((x,206+int(r.integers(0,40)),x+w,220+int(r.integers(30,44))),4,fill=(16,190,60)); x+=w+10
    sign('veg',440,300,veg)
    def meat(d):
        d.text((8,36),'МЯСНАЯ',font=font(98),fill=(235,245,255)); d.text((580,36),'КОРОЛЕВА',font=font(98),fill=(235,245,255)); d.polygon([(456,112),(446,34),(482,70),(506,14),(530,70),(566,34),(556,112)],fill=(255,255,255))
    sign('meat',1180,170,meat)
    def gifts(d):
        d.rectangle((0,0,512,512),fill=(86,104,128)); r=np.random.default_rng(7)
        for _ in range(260): x,y=r.integers(0,512,2); s=r.integers(1,5); d.ellipse((x-s,y-s,x+s,y+s),fill=(190,205,225))
        d.polygon([(170,0),(250,190),(330,0)],fill=(38,92,62)); d.rectangle((0,440,512,512),fill=(226,222,214)); d.rectangle((0,200,26,512),fill=(226,222,214)); d.rectangle((486,200,512,512),fill=(226,222,214))
        for x0,y0,x1,y1,c,rb in ((46,210,206,430,(190,34,70),(235,90,120)),(330,200,470,430,(26,58,128),(90,130,200)),(176,280,340,480,(205,30,34),(240,110,90))):
            d.rounded_rectangle((x0,y0,x1,y1),14,fill=c); m=(x0+x1)//2; d.rectangle((m-10,y0,m+10,y1),fill=rb); d.rectangle((x0,y0+34,x1,y0+44),fill=tuple(int(v*.7) for v in c)); d.ellipse((m-44,y0-34,m-2,y0+6),outline=rb,width=9); d.ellipse((m+2,y0-34,m+44,y0+6),outline=rb,width=9)
    im=Image.new('RGB',(512,512)); gifts(ImageDraw.Draw(im)); im.save(f'{OUT}/print_gifts.png')
    # витринные экраны без различимого содержания: в видео видны только цветные пятна
    for nm,c1,c2,seed in (('screen_magenta',(255,60,190),(255,235,250),1),('screen_blue',(90,170,240),(225,240,255),2),('screen_shop',(250,238,215),(150,165,185),3)):
        a=noise(256,256,30,18,seed+100,3); b=noise(256,256,14,26,seed+110,3); t=np.clip(.5+.35*a,0,1)[...,None]; im=np.array(c1)*(1-t)+np.array(c2)*t; im*=np.clip(.75+.3*b,.15,1.2)[...,None]; save(nm,(im/255))
JOBS=dict(wood=wood,concrete=concrete,paver=paver,asphalt=asphalt,grass=grass,metal=metal,curtain=glasscurtain,far=outer_pavers,
 signs=lambda:(rules_board(),signs()),
 orange=lambda:brick('brick_orange',16,4,(.74,.575,.42),.035,5,(.66,.52,.39),.9,.78,11),
 red=lambda:brick('brick_red',16,4,(.54,.285,.225),.07,5,(.40,.25,.21),.9,.76,12),
 dark=lambda:brick('brick_dark',16,5,(.36,.325,.30),.13,8,(.13,.12,.115),1.2,.55,13,.22))
if __name__=='__main__':
    import sys
    for j in (sys.argv[1:] or JOBS): JOBS[j]()
