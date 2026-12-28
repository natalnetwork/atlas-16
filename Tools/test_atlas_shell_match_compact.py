"""Equivalent dispatch through original and folded-command assembled ROM."""
import argparse,random,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument("--legacy-red",action="store_true");a=p.parse_args()
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    opts=dict(desktop_font=font,desktop_pointer=True,desktop_cursor=True,desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,sound_test=True,monitor_import=True,app_text=True,app_gui=True)
    with tempfile.TemporaryDirectory() as td:
        def make(name,opt):
            d=Path(td)/name;m=build_boot(d,**opts,**opt)
            return [int(w,16) for w in (d/"atlas_boot.hex").read_text().splitlines()],first_pass((d/"atlas_boot.asm").read_text().splitlines())
        old,lo=make("old",{});new,ln=make("new",{} if a.legacy_red else {"match_compact":True})
        assert len(new)<len(old)-300,(len(old),len(new),"folded matchers must save ROM")
        names=("HELP VERSION MOUNT DIR MORE MODE MODE_TEXT MODE_GRAPHICS DESKTOP BEEP TYPE RUNGUI RUN FONT "
               "TYPE_USAGE RUNGUI_USAGE RUN_USAGE FONT_USAGE UNKNOWN TOO_LONG EMPTY MON_ASM MON_DISASM MON_PUT "
               "MON_LIST MON_MONLEN MON_MONCLR MON_MONITOR MON_USAGE MON_LABEL MON_PUTHEX").split()
        def dispatch(rom,l,s,overflow=False):
            m=Hack();m.ram[157]=len(s);m.ram[158]=int(overflow);m.ram[160:184]=list(map(ord,s[:24]))+[0]*(24-len(s[:24]))
            before=m.ram[160:184];targets={l["SHELL_"+n]:n for n in names if "SHELL_"+n in l};m.pc=l["SHELL_DISPATCH"]
            for _ in range(5000):
                m.step(rom[m.pc])
                if m.pc in targets:
                    assert m.ram[160:184]==before
                    return targets[m.pc]
            raise AssertionError((s,m.pc))
        r=random.Random(1616)
        commands=["HELP","VERSION","MOUNT","DIR","MORE","MODE","MODE TEXT","MODE GRAPHICS","DESKTOP","BEEP","TYPE A.TXT","RUNGUI A.ATX","RUN A.ATX","FONT ATLAS.FNT",
                  "ASM D=A","DISASM 0x1234","PUT @Later","LIST 0","MONLEN","MONCLR","MONITOR","LEN","CLR","LABEL Later","PUTHEX 002A",
                  "TYPE","RUN","RUNGUI","FONT","TYPE ","RUNGUIX","RUNGUI  A","FONTx Y","PUTHEX","DISASM","ASM","MODE BAD","HELP ","","_","RUN A B","TYPE "+"X"*17]
        fixtures=[(s,False) for s in commands]
        for s in commands:
            for _ in range(5):fixtures.append(("".join(c.lower() if r.randrange(2) else c.upper() for c in s),False))
        for _ in range(100):fixtures.append(("".join(r.choice("ABCDxyz012 _") for _ in range(r.randrange(25))),False))
        fixtures.extend([("HELP",True),("X"*24,True)])
        for s,overflow in fixtures:
            a0=dispatch(old,lo,s,overflow);b=dispatch(new,ln,s,overflow)
            assert a0==b,(s,a0,b)
        print(f"PASS compact shell dispatch {len(fixtures)} cases, {len(old)} -> {len(new)} words, {len(old)-len(new)} saved, original command buffer unchanged")
if __name__=="__main__":main()
