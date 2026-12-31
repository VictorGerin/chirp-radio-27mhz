import sys; sys.path.insert(0,'disc'); from mix import *
import mix
# modelo BC547B aproximado (fT ~300 MHz, Cje 11p, Cjc 3,7p, Tf 0,43 ns)
mix.M+=".model BC NPN(Is=7.05f Xti=3 Eg=1.11 Vaf=62.8 Bf=375 Ne=1.36 Ise=68f Ikf=81.6m Br=1.6 Nc=2 Isc=12f Rc=.6 Cjc=3.4p Mjc=.32 Vjc=.54 Cje=11.5p Mje=.336 Vje=.75 Tr=10n Tf=410p Itf=1.3 Vtf=4 Xtf=40 Rb=60)\n"
def med(tr,RE,Cj,Rl,REo,vr=10e-3):
    o=mix.subprocess.run
    M0=net.__globals__
    import types
    # troca o modelo
    s=mix.net.__code__
    return None
