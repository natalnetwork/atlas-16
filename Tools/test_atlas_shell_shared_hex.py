"""Both native hexadecimal output paths, exact queue for many word values."""
import random,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1]
def main():
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    opts=dict(desktop_font=font,desktop_pointer=True,desktop_cursor=True,
              desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
              sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True)
    with tempfile.TemporaryDirectory() as td:
        def make(name,opt):
            d=Path(td)/name
            build_boot(d,**opts,**opt)
            return [int(w,16) for w in (d/"atlas_boot.hex").read_text().splitlines()],first_pass((d/"atlas_boot.asm").read_text().splitlines())
        a,la=make("old",{"shared_hex":False});b,lb=make("new",{"shared_hex":True})
        assert len(b)<=len(a)-350,(len(a),len(b),"shared hexadecimal formatter must save at least 350 words")
        rng=random.Random(1616);values=list(range(256))+[0x100,0x7fff,0x8000,0xffff,0xaaaa,0x5555]+[rng.randrange(65536) for _ in range(300)]
        def run(rom,labels,name,addr,value,status):
            m=Hack();m.ram[addr]=value;m.ram[188]=status;m.ram[192:233]=[0xdead]*41;m.pc=labels[name]
            for i in range(4000):
                m.step(rom[m.pc])
                if m.pc==labels["KEY_POLL"]:break
            else:raise AssertionError((name,value,m.pc))
            assert m.ram[addr]==value and m.ram[155]==2 and m.ram[157:160]==[0,0,0]
            return m.ram[188],m.ram[192:233]
        for value in values:
            for name,addr,status in [("SHELL_RUN_SUCCESS",9218,19),("SHELL_MON_ASM_OUTPUT",14110,52),("SHELL_MON_ASM_OUTPUT",14110,56)]:
                x=run(a,la,name,addr,value,status);y=run(b,lb,name,addr,value,status)
                assert x==y,(name,value,x,y)
                q=y[1];assert "".join(map(chr,q[:q.index(0)]))==("\nRUN OK 0x" if status==19 else "\n0x")+f"{value:04X}\nATLAS>"+("" if status==19 else " "),(name,value,q)
        print(f"PASS shared hex {3*len(values)} native queue cases, {len(a)} -> {len(b)} words, {len(a)-len(b)} saved")
if __name__=="__main__":main()
