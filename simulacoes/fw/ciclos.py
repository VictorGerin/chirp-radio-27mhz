"""Executa o binario do Cortex-M3 num emulador e soma os ciclos de cada instrucao (tabela da ARM)."""
import subprocess,struct,sys; from unicorn import *; from unicorn.arm_const import *; from capstone import *
import collections
OPT=sys.argv[1] if len(sys.argv)>1 else "-O2"
open("m.ld","w").write("SECTIONS{ . = 0x08000000; .text : {*(.text* .rodata*)} . = 0x20000000; .data : {*(.data*)} .bss : {*(.bss* COMMON)} }")
open("m.c","w").write('#include "radio.h"\nradio_t R; uint16_t A[640]; pacote_t P; int32_t X[128],Y[128];\nint main(void){return 0;}\n')
subprocess.run(f"arm-none-eabi-gcc -std=c99 -mcpu=cortex-m3 -mthumb {OPT} -ffreestanding -nostartfiles -T m.ld m.c radio.c -lgcc -o m.elf",shell=True,check=True)
sy={l.split()[2]:int(l.split()[0],16) for l in subprocess.check_output(["arm-none-eabi-nm","m.elf"],text=True).splitlines() if len(l.split())==3}
print(subprocess.check_output(["arm-none-eabi-size","m.elf"],text=True))
subprocess.run("arm-none-eabi-objcopy -O binary -j .text m.elf m.bin",shell=True,check=True); code=open("m.bin","rb").read()
mu=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS); mu.mem_map(0x08000000,0x20000); mu.mem_map(0x20000000,0x10000); mu.mem_write(0x08000000,code)
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS); cache={}; st=dict(c=0,n=0,ant=None)
def custo(a,sz):
    i=next(md.disasm(code[a-0x08000000:a-0x08000000+sz],a),None)
    if i is None: return 1,False
    m=i.mnemonic.split(".")[0]; regs=i.op_str.count(",")+1
    if m.startswith(("ldm","stm","pop","push")): return 1+regs+(3 if "pc" in i.op_str else 0),False
    if m.startswith(("ldrd","strd")): return 3,False
    if m.startswith("ldr"): return 2,False
    if m.startswith("str"): return 1.5,False
    if m.startswith(("smlal","umlal")): return 6,False
    if m.startswith(("smull","umull")): return 4.5,False
    if m.startswith(("mla","mls")): return 2,False
    if m.startswith(("sdiv","udiv")): return 9,False
    if m[0]=="b" and not m.startswith(("bic","bf")) or m.startswith("cb"): return 1,True
    return 1,False
def hk(uc,a,sz,u):
    if st["ant"] is not None and a!=st["ant"]: st["c"]+=2     # desvio tomado
    x=cache.get(a) or cache.setdefault(a,custo(a,sz)); st["c"]+=x[0]; st["n"]+=1; st["ant"]=a+sz
mu.hook_add(UC_HOOK_CODE,hk)
def chama(f,*a):
    st.update(c=0,n=0,ant=None)
    for r,v in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),a): mu.reg_write(r,v&0xffffffff)
    mu.reg_write(UC_ARM_REG_SP,0x2000FF00); mu.reg_write(UC_ARM_REG_LR,0x0801FFF1); mu.emu_start(sy[f]|1,0x0801FFF0); return mu.reg_read(UC_ARM_REG_R0),st["c"],st["n"]
if __name__=="__main__":
    import numpy as np; from sim import *
    r=np.random.default_rng(3); chama("radio_inicia",sy["R"]); dd=bytes(range(20,43)); s,t=monta(dd); ph,on=onda(s,t,10,-10,.02,int(.27*FS)//640*640); x=adc(Ed(60)*G*on*np.cos(2*np.pi*ph),r)
    ta=0; hist=collections.defaultdict(list)
    mu.mem_write(sy["A"],x[:640].tobytes()); print("fft128 ciclos",chama("fft128",sy["X"],sy["Y"])[1]," janela",chama("radio_janela",sy["R"],100,1,0)[1])
    chama("radio_inicia",sy["R"]); oE=sy["R"]+Rad.estado.offset; ok=0; carga=[]
    for i in range(0,len(x),640):
        mu.mem_write(sy["A"],x[i:i+640].tobytes()); _,c,_=chama("radio_adc",sy["R"],sy["A"],640); tot=c; hist["adc"].append(c)
        for _ in range(6):
            e=mu.mem_read(oE,1)[0]; rr,c,_=chama("radio_processa",sy["R"],sy["P"]); tot+=c
            if c>5000: hist["estado %d"%e].append(c)
            if rr: p=Pac.from_buffer_copy(bytes(mu.mem_read(sy["P"],C.sizeof(Pac)))); ok+=bytes(p.dados[:p.n])==dd; print("pacote no Cortex-M3: certo?",bytes(p.dados[:p.n])==dd)
            if c<5000: break
        carga.append((e,tot))
    disp=640/FS*72e6
    for k,v in hist.items(): print(k,"chamadas",len(v),"ciclos medio %.0f max %.0f"%(np.mean(v),max(v)))
    print("tempo da CPU: interrupcao %.0f%%"%(np.mean(hist["adc"])/disp*100)," busca %.0f%%"%(np.mean(hist["estado 0"])/(disp*4)*100)," confirma %.0f%%"%(np.mean(hist["estado 1"])/(disp*8)*100)," dados %.0f%%"%(np.mean(hist["estado 2"])/(disp*8)*100))
