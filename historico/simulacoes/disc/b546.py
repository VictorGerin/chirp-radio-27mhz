import sys; sys.path.insert(0,'disc'); from v3 import *
cv=np.load("disc/cv.npy")
with Pool(2) as p:
    for r in p.imap(job,[(f"b{b}tf{tf}",cv,1.7e-6,16e-12,dict(b=b,tf=tf)) for b,tf in((110,410),(110,640),(300,410))]): print(r,flush=True)
