#!/usr/bin/env python3
"""Actual guest setup bundle validation and double-bank publication.

Synthetic banked memory only. No live hardware, no HPS/DDR access.
"""
import argparse,copy,json,tempfile,shutil,subprocess
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
from atlas_editor_setup_pack import encode_bundle,build_files
CONFIG=ROOT/"Software/apps/atlas_edit_languages.json";SRC=ROOT/"Software/os/native_setup_load.asm"
BANKS=(215,216);WP=0x4000;LIMIT=1792
def assembled():
    src=["@SETUP_LOAD","0;JMP","(RETURN)","@RETURN","0;JMP"]
    for p in (SRC,ROOT/"Software/os/native_document_lex.asm",ROOT/"Software/os/native_word_class.asm",ROOT/"Software/os/native_indent_plan.asm",ROOT/"Software/os/native_theme_validate.asm"):
        src+=p.read_text().splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels
def cases():
    cfg=json.loads(CONFIG.read_text());plain=encode_bundle(cfg,0);a=encode_bundle(cfg,1);p=encode_bundle(cfg,2);c=encode_bundle(cfg,3);j=encode_bundle(cfg,4);h=encode_bundle(cfg,5)
    files=build_files(cfg);assert set(files)=={"EDITOR.ASE","PLAIN.ASP","BASIC.ASP","PYTHON.ASP","C.ASP","JACK.ASP","HACK.ASP"}
    # Tuple: data, expected profile, marker, FS status, declared bytes,
    # fault type (0 none,1 initial select,2 write corruption,3 WP select,
    # 4 restore selector), fault index, expected load result.
    out=[]
    def add(data,profile,status=1,marker=2,fs=12,nbytes=None,fault=0,at=0):
        out.append((data,profile,marker,fs,2*len(data) if nbytes is None else nbytes,fault,at,status))
    add(plain,0);add(a,1);add(p,2);add(c,3);add(j,4);add(h,5)
    add(a,1,2,marker=1);add(a,1,2,fs=4);add(a,2,2);add(a,1,2,nbytes=2*len(a)-1);add(a,1,2,nbytes=2*len(a)+2)
    for off,val in [(0,0),(1,0),(2,2),(3,6),(4,len(a)+1),(5,5),(5,1793),(6,99),(7,8),(8,19),(9,1)]:
        bad=a.copy();bad[off]=val;add(bad,1,2)
    # Corrupt each section independently after header passed.
    w0=10;r0=w0+a[5];i0=r0+a[6];t0=i0+a[7]
    for off,val in [(w0,0),(w0+a[5]-1,0),(r0+4,9),(r0+11,a[5]+1),(r0+99,1),
                    (i0+5,0),(i0+3,a[7]+1),(t0+4,16),(t0+19,256)]:
        bad=a.copy();bad[off]=val;add(bad,1,2)
    add(a,1,2,fault=1);add(a,1,2,fault=2,at=7);add(a,1,2,fault=2,at=len(a)-1);add(a,1,2,fault=3)
    modified=copy.deepcopy(cfg);modified["languages"][0]["words"]["keyword"].append("MINE");modified["colors"]["text"]["keyword"]="#ff0000"
    add(encode_bundle(modified,1),1)
    add(a,1,3,fault=4);add(p,2,3) # sticky quarantine, no bank touch
    return out
class CPU(Hack):
    def __init__(self):
        super().__init__();self.bank=0x4567;self.banks={b:[0xdead]*4096 for b in BANKS}
        self.writes=0;self.reads=0;self.selects=0;self.fail_select=None;self.corrupt=None
    def read(self,a):
        if a==0x6430:return self.bank
        if 28672<=a<32768:
            b=self.bank&0x3fff
            assert b in BANKS and self.bank&WP,("external read not protected",self.bank,a)
            self.reads+=1;return self.banks[b][a-28672]
        assert a in (20,44,131) or 3110<=a<=3190 or 4096<=a<6208 or 6220<=a<=6246 or 6400<=a<7168 or 8192<=a<9984,("unexpected native read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        v&=65535
        if a==0x6430:
            self.selects+=1
            if self.fail_select==v:self.fail_select=None;return
            self.bank=v;return
        if 28672<=a<32768:
            b=self.bank&0x3fff
            assert b in BANKS and not(self.bank&WP)
            assert self.ram[3110]==0 or b!=214+self.ram[3110],"active setup written"
            off=a-28672;assert off<LIMIT
            self.banks[b][off]=v^(1 if off==self.corrupt else 0);self.writes+=1;return
        assert 3110<=a<=3190 or 4096<=a<6208 or 6220<=a<=6246 or 6400<=a<7168 or 8192<=a<9984,("unexpected native write",a,self.pc)
        super().write(a,v)
def main():
    arg=argparse.ArgumentParser();arg.add_argument("--rtl",action="store_true");args=arg.parse_args()
    rom,l=assembled();m=CPU();steps=0;fixtures=cases();checked=0
    for i,(data,profile,marker,fs,nbytes,fault,at,expected) in enumerate(fixtures):
        before=m.ram[3110:3117];active=before[0];old_bank=m.bank;old_banks={b:m.banks[b][:] for b in BANKS};n=m.writes
        inactive=2 if active==1 else 1;target=214+inactive
        m.ram[20]=marker;m.ram[44]=fs;m.ram[131]=nbytes
        m.ram[4096:6144]=[0xdead]*2048;m.ram[4096:4096+len(data)]=data
        m.ram[3117]=profile;m.ram[3118]=l["RETURN"];m.ram[3119]=0
        m.fail_select={1:target,3:target|WP,4:old_bank}.get(fault);m.corrupt=at if fault==2 else None
        m.ram[3140]=1 # previous staged configuration must become unusable
        m.pc=0
        for k in range(500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",i,m.pc))
        steps+=k+1;assert m.ram[3119]==expected,(i,expected,m.ram[3119],m.ram[3110:3121])
        assert m.ram[3140]==0
        if expected!=3:assert m.bank==old_bank
        if active:assert m.banks[214+active]==old_banks[214+active]
        if expected==1:
            slot=3111+(inactive-1)*3;gen=0 if active==0 else before[1+(active-1)*3]
            assert m.ram[3110]==inactive and m.ram[slot:slot+3]==[gen+1,profile,len(data)]
            assert m.banks[target][:len(data)]==data and m.writes==n+len(data)
            checked+=len(data)
        else:
            assert m.ram[3110:3117]==before,("metadata changed on error",i)
            if not fault:assert m.writes==n
        if expected==3:assert m.ram[3120]==1
    print(f"PASS native setup loader {len(fixtures)} cases, {steps} actual Hack instruction steps, {checked} published words, {len(rom)} ROM words")
    if args.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                f.write(f"{len(fixtures)}\n")
                for data,profile,marker,fs,nbytes,fault,at,status in fixtures:f.write(f"{len(data)} {profile} {marker} {fs} {nbytes} {fault} {at} {status}\n"+words(data))
            subprocess.run(cc+["-g2012","-s","tb_native_setup_load","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_setup_load.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=300)
if __name__=="__main__":main()
