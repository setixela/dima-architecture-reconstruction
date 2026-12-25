"""Проявка EXR → PNG: ореолы ламп (как у телефонной оптики), AgX-подобная кривая, лёгкий шум. python3 tools/grade.py in.exr out.png [экспозиция] [сила ореола]"""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import cv2,numpy as np,sys
def grade(I,ex=1.,glow=1.,grain=.004):
    I=np.nan_to_num(I[...,:3][...,::-1].astype(np.float32),posinf=1e3).clip(0,400)*ex; h=I.shape[0]; s=h/720
    B=np.maximum(I-1.2,0).clip(0,30); G=0
    for r,w in((1.6,.12),(5,.055),(16,.018),(60,.004)): G=G+w*cv2.GaussianBlur(B,(0,0),r*s)
    x=I+G*glow
    # общая яркостная кривая с мягким плечом и сохранением оттенка
    L=x@np.array([.2126,.7152,.0722],np.float32); f=lambda v:(v*(2.51*v+.03))/(v*(2.43*v+.59)+.14); T=f(x*.62); lum=f(L*.62)[...,None]; y=x/np.maximum(L[...,None],1e-6)*lum; k=np.clip((L[...,None]-.6)/2.2,0,1); y=y*(1-k)*.55+T*(1-(1-k)*.55)
    y=np.clip(y,0,1); y=np.where(y<.0031308,y*12.92,1.055*np.power(np.maximum(y,1e-6),1/2.4)-.055); y+=np.random.default_rng(1).normal(0,grain,y.shape[:2])[...,None]
    return (y.clip(0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    I=cv2.imread(sys.argv[1],cv2.IMREAD_UNCHANGED); cv2.imwrite(sys.argv[2],grade(I,float(sys.argv[3]) if len(sys.argv)>3 else 1.,float(sys.argv[4]) if len(sys.argv)>4 else 1.)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,6])
