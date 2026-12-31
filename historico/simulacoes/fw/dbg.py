from sim import *
r=np.random.default_rng(5); A=.06; c=0
for q in range(600):
    R=novo(); dd=bytes(r.integers(0,128,3,dtype=np.uint8)); s,t=monta(dd); pt,pr=r.uniform(-20,20,2); t0=r.uniform(.003,.02); ph,on=onda(s,t,pt,pr,t0,int((t0+len(s)*TS+.024)*FS)//640*640); x=adc(A*on*np.cos(2*np.pi*ph),r); o=passa(R,x)
    if not any(z[1]==dd for z in o):
        c+=1; R=novo(); p=Pac(); ant=None; verd=t0*FS/8
        if c>4: continue
        print("--- falha F",round(27e6*(pt-pr)*1e-6/(BW/128),2),"simb",s[3:],"dados comecam",round(verd+1920,1))
        for i in range(0,len(x),64):
            L.radio_adc(C.byref(R),np.ascontiguousarray(x[i:i+64]),64)
            for _ in range(3):
                L.radio_processa(C.byref(R),C.byref(p)); e=(R.estado,R.conta,R.alarme)
                if e!=ant: print(e,"ini",R.ini/256,"sobe",round(R.sobe/65536,2),"desv",round(R.desvio/65536,2),"corr",round(R.corr/65536,2),list(R.simb[:R.conta]) if R.estado==2 else "","rel",R.rel); ant=e
print(c)
