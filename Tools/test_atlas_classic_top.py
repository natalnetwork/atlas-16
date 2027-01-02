#!/usr/bin/env python3
"""ATC1 through the complete Atlas core, distinct loader and HID paths."""
import argparse,subprocess,tempfile,sys,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from atlas_classic_rom import stage,verify
from hackasm import first_pass,second_pass
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
    a=p.parse_args();tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    cc=[str(tool/'bin/iverilog'),'-B',str(lib),'-g2012'];vv=[str(tool/'bin/vvp'),'-M',str(lib)]
    hw=ROOT/'Hardware';top='tb_atlas_classic_top';font=hw/'experimental/atlas_native12x21.hex'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/'sim.vvp';words=[0]*32768
        def at(addr,asm):
            lines=asm.splitlines();code=[int(w,2) for w in second_pass(lines,first_pass(lines))]
            words[addr:addr+len(code)]=code
        at(0,'@24576\n0;JMP')
        at(24576,'@KBD\nD=M\n@32\nM=D\n@SCREEN\nM=D\n@25664\nD=M\n@33\nM=D\n@25760\nD=M\n@34\nM=D\n@25760\nM=1\n@32767\n0;JMP')
        at(32767,'@321')
        hack=d/'original.hack';hack.write_text(''.join(f'{w:016b}\n' for w in words))
        rec=stage(hack,d/'classic');payload=(d/'classic/classic.bin').read_bytes()
        assert verify(payload,rec['sha256'])
        rom=d/'classic.hex';rom.write_text(''.join(f'{w:04x}\n' for w, in struct.iter_unpack('<H',payload)))
        # Same simulator-only compatibility alias used by the existing full
        # native HID regression. Hardware CPU source remains untouched.
        alias=d/'hack_cpu.sv';cpu=(hw/'hack_cpu.sv').read_text()
        old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),'
        assert cpu.count(old)==1
        alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
        args=[*cc,'-s',top,f'-P{top}.FONT_FILE="{font}"','-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'-Y','.sv',
              '-o',str(out),str(hw/'experimental'/f'{top}.sv'),str(hw/'atlas16_top.sv'),str(hw/'atlas_file_guest_mmio.sv'),str(alias)]
        subprocess.run(args,check=True,capture_output=True,text=True,timeout=60)
        result=subprocess.run([*vv,str(out),f'+fixture={rom}',f'+digest={rec["sha256"]}'],capture_output=True,text=True,timeout=300)
        assert result.returncode==0 and 'PASS full Atlas Classic source core' in result.stdout,(result.returncode,result.stdout,result.stderr)
        print('Verified original .hack digest:',rec['sha256']);print(result.stdout.strip())
if __name__=='__main__':main()
