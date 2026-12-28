"""Actual Hack instruction execution of the isolated ATX3 image loader."""
from pathlib import Path
import random, struct, sys
from atlas_app import decode, encode, AppError, TEXT, GUI, BOTH
from atlas_edit_app import editor_image
from hack_ref import Hack

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from hackasm import first_pass, second_pass

def assemble_load():
    source=["(RETURN)","@RETURN","0;JMP"] + (ROOT/"Software/os/atx3_load.asm").read_text().splitlines()
    labels=first_pass(source)
    words=[int(w,2) for w in second_pass(source,labels.copy())]
    return words,labels

def cases():
    simple=encode([(1,65535),(2,0),(18,35),(18,39),(21,0)],TEXT,0,65535,1,1)
    yield simple,len(simple),12
    for mode in TEXT,GUI,BOTH:
        raw=editor_image(mode)
        yield raw,len(raw),12
    maximg=encode([(1,65535)]*1018,BOTH,1017,0,2048,32767)
    yield maximg,4096,12
    def changed(raw,i,v):
        b=bytearray(raw);struct.pack_into("<H",b,i*2,v);return bytes(b)
    edges=(0,1,2,3,4,8,12,16,17,18,19,20,21,22,23,24,25,31,32,39,40,63,64,65,1017,1018,1019,2047,2048,2049,4095,4096,4097,32766,32767,32768,65534,65535)
    for i in range(12):
        for v in edges:
            raw=changed(simple,i,v)
            yield raw,len(raw),12
    for flags,t,g in ((1,0,65535),(2,65535,0),(3,0,0)):
        for op in (*range(24),32767,32768,65535):
            for arg in (0,1,2,31,32,39,40,63,64,32767,32768,65535):
                raw=encode([(21,0),(op,arg)],flags,t,g,2048,32767)
                yield raw,len(raw),12
    for n in (0,1,2,15,23,24,25,27,28,4095,4096,4097,32767,32768,65535):
        yield simple,n,12
    for s in (0,1,9,11,13,32768,65535):yield simple,len(simple),s
    for trunc in range(len(simple)):yield simple[:trunc],trunc,12
    for extra in (b"\x00",b"\x00\x00",b"\x00"*4):
        yield simple+extra,len(simple+extra),12
    r=random.Random(0xA163)
    for _ in range(180):
        raw=bytearray(simple)
        for i in range(r.randrange(1,5)):raw[r.randrange(len(raw))]=r.randrange(256)
        raw=bytes(raw);yield raw,len(raw),12
    yield simple,len(simple),12

def expect(raw,n,s):
    if n!=len(raw) or s!=12:return 2
    try:decode(raw)
    except AppError:return 2
    return 1

class Guarded(Hack):
    def read(self,a):
        a &= 32767
        assert a in (44,131,9000) or 9001<=a<9010 or 4096<=a<self.bound,("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        a &= 32767
        assert 9001<=a<9010 or 6144<=a<self.copybound,("write",a,self.pc)
        super().write(a,v)

def check(m,rom,labels,raw,n,s):
    m.bound=4096+min(n,len(raw),4096)//2
    m.copybound=6144+min(n,len(raw),4096)//2 if expect(raw,n,s)==1 else 6144
    m.ram[44]=s;m.ram[131]=n
    data=raw[:4096].ljust(4096,b"\xA5")
    m.ram[4096:6144]=struct.unpack("<2048H",data)
    m.ram[9000]=labels["RETURN"]
    before=m.ram[:]
    m.pc=labels["ATX3_LOAD"]
    for cycles in range(150000):
        m.step(rom[m.pc])
        if m.pc==labels["RETURN"]:break
    else:raise AssertionError("bounded loader exceeded instruction quota")
    want=expect(raw,n,s)
    assert m.ram[9001]==want,(raw[:32].hex(),n,s,m.ram[9001],want)
    if want==1:
        assert m.ram[6144:m.copybound]==before[4096:m.bound]
    assert m.ram[:6144]==before[:6144]
    assert m.ram[m.copybound:9001]==before[m.copybound:9001]
    assert m.ram[9010:]==before[9010:]
    return cycles+1

def main():
    rom,labels=assemble_load()
    m=Guarded();m.ram[:]=[0x5a5a]*len(m.ram)
    count=good=cycles=peak=0
    for raw,n,s in cases():
        c=check(m,rom,labels,raw,n,s);count+=1;good+=expect(raw,n,s)==1;cycles+=c;peak=max(peak,c)
    print(f"PASS native ATX3 loader {count} cases ({good} accepted, {count-good} rejected), {cycles} Hack instructions, max {peak}, ROM {len(rom)-2} words")
if __name__=="__main__":main()
