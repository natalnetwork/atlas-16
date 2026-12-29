"""Differential native shell dispatch with exact old and packed prefix matcher."""
import random,tempfile,argparse,subprocess,shutil
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1]
VERBS=["HELP","VERSION","MOUNT","DIR","MORE","MODE","MODE TEXT","MODE GRAPHICS","DESKTOP","BEEP",
       "TYPE","RUNGUI","RUN","FONT","BASIC","SETUP","NEW","ASM","DISASM","PUT","LIST",
       "MONLEN","MONCLR","MONITOR","LEN","CLR","LABEL","PUTHEX"]
TARGETS={"SHELL_"+x.replace(" ","_") for x in VERBS[:17]}
TARGETS|={"SHELL_MON_"+x for x in VERBS[17:] if x not in ("LEN","CLR")}
TARGETS|={"SHELL_"+x+"_USAGE" for x in VERBS[10:17]}
TARGETS|={"SHELL_MON_USAGE","SHELL_UNKNOWN","SHELL_TOO_LONG","SHELL_EMPTY"}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--rtl",action="store_true");args=ap.parse_args()
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    opts=dict(desktop_font=font,desktop_pointer=True,desktop_cursor=True,
        desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
        sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,
        native_editor_services=True,native_basic_division=True)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);profiles=[]
        for i in (0,1):
            d=p/str(i);meta=build_boot(d,**opts,shell_key_match=bool(i))
            labels=first_pass((d/"atlas_boot.asm").read_text().splitlines())
            rom=[int(w,16) for w in (d/"atlas_boot.hex").read_text().splitlines()]
            assert TARGETS<=labels.keys(),TARGETS-labels.keys()
            profiles.append((meta["rom_words"],labels,rom))
        assert profiles[0][0]-profiles[1][0]>=250,tuple(x[0] for x in profiles)
        rng=random.Random(1629)
        cases=set(["","A","BE","RUN","RUNX","RUNGUIX","PUTHEX","PUTHEXX","MON","MODE x","MODE TEXTX"])
        for v in VERBS:
            for n in range(len(v)+1):cases.add(v[:n])
            for s in (""," "," X","XYZ"," X.Y","  X"," "+"A"*16," "+"A"*17," "+"A"*24):
                if len(v+s)<=24:cases.add(v+s);cases.add((v+s).lower())
            for i,ch in enumerate(v):
                for replacement in ("A","0"," ","_","!","~"):
                    cases.add(v[:i]+replacement+v[i+1:])
        for _ in range(1600):
            x=rng.choice(VERBS)
            if rng.randrange(2):x="".join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 !") for _ in range(rng.randrange(25)))
            else:x=x[:rng.randrange(len(x)+1)]+rng.choice(["?"," A","x"," "])
            cases.add(x[:24])
        counts=[0,0];vectors=[]
        def dispatch(profile,line,seed,overflow=False):
            i,labels,rom=profile;c=Hack();c.ram[157]=len(line);c.ram[158]=int(overflow)
            local=random.Random(seed);c.ram[160:184]=[local.randrange(65536) for _ in range(24)]
            c.ram[160:160+len(line)]=list(map(ord,line))
            c.ram[4708:4732]=[local.randrange(65536) for _ in range(24)]
            orig=c.ram[:];c.pc=labels["SHELL_DISPATCH"];targets={labels[k]:k for k in TARGETS}
            for step in range(3000):
                if c.pc in targets:
                    assert c.ram[160:184]==orig[160:184]
                    assert c.ram[157:159]==orig[157:159]
                    assert all(c.ram[a]==orig[a] for a in range(16384) if not(4708<=a<4732 or a in (159,185,186)))
                    return targets[c.pc],step,orig[160:184]
                c.step(rom[c.pc])
            raise AssertionError((line,c.pc))
        for seed,line in enumerate(sorted(cases)):
            for overflow in (False,True) if seed%100==0 else (False,):
                a,sa,words=dispatch(profiles[0],line,seed,overflow);b,sb,_=dispatch(profiles[1],line,seed,overflow)
                assert a==b,(line,a,b);counts[0]+=sa;counts[1]+=sb
                vectors.append((len(line),int(overflow),profiles[1][1][a],words))
        print(f"PASS exact shell dispatch {len(cases)} lines, two profiles {profiles[0][0]} -> {profiles[1][0]} words, steps {counts}")
        if args.rtl:
            _,labels,rom=profiles[1];rom=rom.copy();rom[:2]=[labels["SHELL_DISPATCH"],0xea87]
            (p/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            with (p/"vectors").open("w") as out:
                out.write(f"{len(vectors)}\n")
                for n,overflow,target,words in vectors:out.write(f"{n} {overflow} {target}\n"+" ".join(f"{x:04x}" for x in words)+"\n")
            tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
            cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
            vv=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
            subprocess.run(cc+["-g2012","-s","tb_native_shell_key_match","-o",str(p/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_shell_key_match.sv")],check=True)
            subprocess.run(vv+[str(p/"tb"),f"+rom={p/'rom.hex'}",f"+fixture={p/'vectors'}"],check=True,timeout=300)

if __name__=="__main__":main()
