"""Actual assembled native page validator; checksum is not authorization."""
import struct
from pathlib import Path
from atlas_atx3_banked import first_pass,second_pass
from hack_ref import Hack
from test_atlas_native_office_dialog_page import oracle
from test_atlas_native_office_intent_client import Notice,BOOT,GEN
from test_atlas_file_rpc import Rcp

BASE=3616;END=3720;ELO,EHI,FIRST,PROFILE,STATUS,PTR,LEFT,LEN,CHAR,SUM,ROW,RET=range(3720,3732)
class Guarded(Hack):
    def __init__(self,page,notice,first):
        super().__init__();self.ram[BASE:END]=page;self.ram[ELO:PROFILE+1]=[notice.serial&65535,notice.serial>>16,first,notice.profile]
        self.ram[3610]=self.ram[3611]=notice.owner;self.ram[2805]=notice.mode;self.ram[2806]=notice.bank
        self.ram[25]=146+notice.save;self.ram[156]=notice.key_sequence;self.writes=[]
    def read(self,a):
        a&=32767
        assert BASE<=a<=RET or a in (3610,3611,2805,2806,25,156),(self.pc,a,'read')
        return super().read(a)
    def write(self,a,v):
        a&=32767;assert STATUS<=a<=RET,(self.pc,a,'write')
        self.writes.append(a);return super().write(a,v)
def main():
    srcpath=Path(__file__).resolve().parents[1]/'Software/os/atlas_office_dialog_page.asm'
    assert srcpath.is_file(),'native bounded page validator missing'
    src=['@DONE','D=A',f'@{RET}','M=D','@ADP_VALIDATE','0;JMP','(DONE)','@DONE','0;JMP']+srcpath.read_text().splitlines()
    from hackasm import strip_line
    src=[strip_line(x) for x in src if strip_line(x)]
    lbl=first_pass(src);sym=lbl.copy();rom=[int(x,2) for x in second_pass(src,sym)];assert sym==lbl
    checks=0;cycles=0;maximum=0
    def run(page,n,first,ok,mutate=None):
        nonlocal checks,cycles,maximum
        m=Guarded(page,n,first)
        if mutate:mutate(m)
        before=m.ram[:]
        for steps in range(16000):
            m.step(rom[m.pc])
            if m.pc==lbl['DONE']:break
        else:raise AssertionError(('timeout',m.pc))
        assert m.ram[STATUS]==int(ok),(ok,first,page[:36],m.ram[STATUS],m.pc)
        assert m.ram[:STATUS]==before[:STATUS] and m.ram[RET+1:]==before[RET+1:]
        assert m.ram[BASE:END]==page and all(STATUS<=a<=RET for a in m.writes)
        checks+=1;cycles+=steps+1;maximum=max(maximum,steps+1)
    receipt=Rcp();receipt.generation=0x12345678;receipt.sectors=32767;receipt.digest[:]=bytes(range(32))
    def words(n,files,first):return list(struct.unpack('<104H',oracle(receipt,n,files,first)))
    for p in (1,2,3):
        for mode in (1,2):
            for save in (0,1):
                n=Notice(BOOT,GEN,0xabcdef01,77,65535,p,mode,1,save)
                for count in (0,1,3,4,5,255,256):
                    ext='.ASH' if p==1 else '.ADB';files={f'F{i:03}'+ext:b'x' for i in range(count)}
                    for first in sorted(set((0,((max(count,1)-1)//4)*4))):run(words(n,files,first),n,first,True)
    n=Notice(BOOT,GEN,0x12340001,77,9,1,2,0,0)
    page=words(n,{'A.ASH':b'a','B_2.ASH':b'b','C-3.ASH':b'c','ZZZZZZZZZZZZ.ASH':b'd'},0)
    for i in range(104):
        for bit in range(16):
            bad=page[:];bad[i]^=1<<bit;run(bad,n,0,False)
    def repaired(changes):
        w=page[:]
        for k,v in changes.items():w[k]=v
        w[35]=0;w[35]=(-sum(w))&65535
        return w
    for index,value in ((0,0),(1,2),(2,2),(3,0),(4,88),(5,2),(6,1),(7,1),(8,1),(9,10),(10,257),(11,1),(12,3),(33,1),(33,32768),(33,65535),(34,1),
                        (36,46),(36,97),(37,47),(37,0),(39,70),(40,0),(41,65),(36+16,65),(36+17+1,0),(36+17+2,127)):
        run(repaired({index:value}),n,0,False)
    # Name without NUL, bad suffix after a complete legal character sequence, dirty inactive row.
    run(repaired({36+i:65 for i in range(17)}),n,0,False)
    empty=words(n,{},0);empty[36]=65;empty[35]=0;empty[35]=(-sum(empty))&65535;run(empty,n,0,False)
    for field,value in ((3610,0),(3611,78),(2805,3),(2806,1),(25,147),(156,10),(ELO,0),(EHI,0),(FIRST,4),(PROFILE,2)):
        run(page,n,0,False,lambda m,f=field,v=value:m.ram.__setitem__(f,v))
    print('PASS',checks,'native page validations,',cycles,'retired instructions; max',maximum,'ROM words',len(rom)-8)
if __name__=='__main__':main()
