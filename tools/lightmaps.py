"""EXR → веб-карты света. sqrt-кодирование: L = (t^2)*Lmax. python3 tools/lightmaps.py <папка exr> <папка assets> [G F S ENV]"""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import cv2,numpy as np,sys,json
from PIL import Image
src,dst=sys.argv[1:3]; parts=sys.argv[3:] or ['G','F','S','ENV']; mf=dst+'/lightmaps.json'; meta=json.load(open(mf)) if os.path.exists(mf) else {}
rd=lambda n:np.nan_to_num(cv2.imread(f'{src}/{n}.exr',cv2.IMREAD_UNCHANGED)[...,:3].astype(np.float32)).clip(0,1e3)
def enc(name,I,q=92,pct=99.93,top=1e9):
    M=min(top,float(np.percentile(I.max(2),pct))); t=np.sqrt((I/M).clip(0,1)); t+=np.random.default_rng(0).uniform(-.5,.5,t.shape[:2])[...,None]/255
    Image.fromarray((t.clip(0,1)*255+.5).astype(np.uint8)[...,::-1]).save(f'{dst}/{name}.webp',quality=q,method=4); meta[name]=round(M,4); print(name,I.shape,'Lmax',round(M,3),'медиана',np.median(I).round(4),os.path.getsize(f'{dst}/{name}.webp')//1024,'КБ')
if 'G' in parts: # газоны выше плоскости запекания: там берём проход Gl
    g=rd('G'); l=cv2.resize(rd('Gl'),g.shape[1::-1],interpolation=cv2.INTER_LINEAR); k=cv2.dilate((g.max(2)<.012).astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32); k=cv2.GaussianBlur(k,(0,0),2)[...,None]
    enc('lm_ground',g*(1-k)+l*k); enc('lm_veg',cv2.GaussianBlur(rd('Gv'),(0,0),2.5),90)
if 'F' in parts:
    A=np.zeros((2048,2048,3),np.float32); P={'0':(0,0),'4':(1124,0),'10':(1764,0),'8':(0,620),'11':(1510,620),'6':(0,1240),'7':(360,1240)}
    for k,(x,y) in P.items(): I=rd('F'+k); h,w=I.shape[:2]; w=min(w,2048-x); A[2048-y-h:2048-y,x:x+w]=I[:,:w]
    enc('lm_facades',A)
if 'S' in parts:
    from atlas_filter import atlas; enc('lm_structures',atlas(f'{src}/S.exr',os.environ.get('CHARTS',src+'/../web_charts.npz')),92,99.97,5.)
if 'ENV' in parts:
    I=rd('ENV'); cv2.imwrite(f'{dst}/env.hdr',I.clip(0,60)); print('env',os.path.getsize(f'{dst}/env.hdr')//1024,'КБ')
json.dump(meta,open(mf,'w'))
