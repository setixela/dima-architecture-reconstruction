"""Шумоподавление атласа: усреднение в линейной яркости строго внутри своей развёртки. Энергия сохраняется, свет не перетекает между деталями."""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import cv2,numpy as np
from multiprocessing import get_context
K=(1/16,1/4,3/8,1/4,1/16); STEPS=((1,0),(2,0),(4,0),(8,.5),(4,.35),(2,.35)); PADR=2*sum(s for s,_ in STEPS)+4
def band(a): # a: цвет, номера развёрток, сколько строк отрезать сверху и снизу; sig>0 — вес по близости яркости, чтобы сохранить границы теней
    cv2.setNumThreads(1); D,ID,t,b=a; H,W=ID.shape; D=D*(ID>0)[...,None]
    def sh(A,d,ax):
        O=np.zeros_like(A); n=A.shape[ax]
        if ax==0: O[max(0,-d):n-max(0,d)]=A[max(0,d):n-max(0,-d)]
        else: O[:,max(0,-d):n-max(0,d)]=A[:,max(0,d):n-max(0,-d)]
        return O
    for step,sig in STEPS:
        for ax in(0,1):
            N=np.zeros_like(D); T=np.zeros((H,W),np.float32); g=np.log(D.mean(2)+.01) if sig else None
            for k in range(5):
                d=(k-2)*step; w=np.float32(K[k])*(sh(ID,d,ax)==ID)
                if sig: w=w*np.exp(-((sh(g,d,ax)-g)/sig)**2)
                w=w.astype(np.float32); N+=sh(D,d,ax)*w[...,None]; T+=w
            D=N/np.maximum(T,1e-6)[...,None]
    k=np.ones((3,3),np.uint8); M=(ID>0).astype(np.uint8) # поля вокруг развёрток
    for _ in range(2): D=np.where((M>0)[...,None],D,cv2.dilate(D*M[...,None],k)); M=cv2.dilate(M,k)
    return D[t:H-b]
def atlas(exr,npz,workers=2,n=32):
    I=np.nan_to_num(cv2.imread(exr,cv2.IMREAD_UNCHANGED).astype(np.float32)[...,:3]).clip(0,30); R=I.shape[0]; c=np.load(npz); ID=np.zeros((R,R),np.int32)
    X,Y,W,H=(c[k].astype(int) for k in 'xywh')
    for i in np.flatnonzero(c['used']): ID[Y[i]:Y[i]+H[i]-2,X[i]:X[i]+W[i]-2]=i+1
    ID=ID[::-1]; h=R//n; J=[]
    for i in range(n): a,b=max(0,i*h-PADR),min(R,(i+1)*h+PADR); J.append((I[a:b],ID[a:b],i*h-a,b-(i+1)*h))
    with get_context('fork').Pool(workers) as p: return np.concatenate(p.map(band,J,chunksize=1))
