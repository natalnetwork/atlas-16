"""Compare optional compact cursor routine against actual legacy guest."""
from atlas_desktop_cursor_asm import cursor_asm,cursor_words
from test_atlas_desktop_cursor_guest import M
from hack_ref import Hack
from build_atlas_os_boot import first_pass,second_pass
def image(compact):
    src=("@DONE\nD=A\n@14087\nM=D\n@GFX_CURSOR_INIT\n0;JMP\n(DONE)\n@DONE\n0;JMP\n"+cursor_asm(compact=compact)).splitlines()
    labels=first_pass(src);symbols=labels.copy();rom=[int(w,2) for w in second_pass(src,symbols)]
    assert symbols==labels
    return rom,labels["DONE"]
class CompactMachine(M):
    def write(self,a,v):
        if a==14093:return Hack.write(self,a,v)
        return super().write(a,v)
def run(rom,ret,cap,fail):
    m=CompactMachine(cap,fail)
    for n in range(12000):
        m.step(rom[m.pc])
        if m.pc==ret:return (m.bank,m.ram[14088],m.ram[14091],m.ram[14092],m.mem,m.writes,m.commits,m.live,n+1)
    raise AssertionError("cursor init timeout")
def main():
    old,ret=image(False);new,ret2=image(True)
    assert len(new)<len(old)-500,(len(new),len(old))
    assert len(new)<760,(len(new),"shared constant color stubs must save at least 127 additional words")
    cases=[(0xc016,-1),(0,-1),(0xc015,-1)]+[(0xc016,n) for n in range(128)]
    for cap,fail in cases:
        a=run(old,ret,cap,fail);b=run(new,ret2,cap,fail)
        assert a[:-1]==b[:-1],(cap,fail)
    print(f"PASS compact cursor {len(cases)} legacy/native equivalent paths, {len(old)} -> {len(new)} words, savings {len(old)-len(new)}, same readback/write order")
if __name__=="__main__":main()
