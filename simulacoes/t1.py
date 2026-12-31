from cadeia27 import *; import time
rng=np.random.default_rng(3); S=rng.integers(0,N,20); z=fasor(transmite(pino(S))); t=time.time()
for p in(-88,-90,-92,-94,-96):
    e=[]; 
    for i in range(12): 
        ppm=rng.uniform(-50,50); s,a,c,_=decodifica(recebe(z,p,ppm=ppm,rng=rng),20,True); e.append(((s!=S).mean(),round(c/1e0+0),round(-ppm*27.12)))
    print(p,"SNR",round(p-(10*np.log10(KT*1e3*BW)+37),1),np.mean([x[0] for x in e]).round(3),e[:4])
print(time.time()-t)
