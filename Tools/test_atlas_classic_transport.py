#!/usr/bin/env python3
"""Actual ATC1 transport, actual synchronous ROM, actual Classic CPU."""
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
    hw=ROOT/'Hardware';src=hw/'atlas_classic_transport.sv';original=src.read_text()
    tb=hw/'experimental/tb_atlas_classic_transport.sv'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/'sim.vvp';words=[0]*32768
        def at(addr,asm):
            lines=asm.splitlines();code=[int(w,2) for w in second_pass(lines,first_pass(lines))]
            words[addr:addr+len(code)]=code
        at(0,'@24576\n0;JMP')
        at(24576,'@KBD\nD=M\n@SCREEN\nM=D\n@12345\nD=A\n@16\nM=D\n@32767\n0;JMP')
        at(32767,'@321')
        hack=d/'original.hack';hack.write_text(''.join(f'{w:016b}\n' for w in words))
        rec=stage(hack,d/'classic');payload=(d/'classic/classic.bin').read_bytes()
        assert verify(payload,rec['sha256']) and rec['sha256']=='2108df296e8a8d3b35fe91f951d5eec08c21a1fe1fca197cc5a9f53a31105931'
        rom=d/'classic.hex';rom.write_text(''.join(f'{w:04x}\n' for w, in struct.iter_unpack('<H',payload)))
        def run(source,expected):
            args=[*cc,'-s','tb_atlas_classic_transport','-o',str(out),str(source),str(tb),
                  *(str(hw/x) for x in ['atlas_overlay_transport.sv','atlas_sha256_block.sv','atlas_instruction_overlay.sv','hack_cpu.sv'])]
            subprocess.run(args,check=True,capture_output=True,text=True,timeout=60)
            result=subprocess.run([*vv,str(out),f'+fixture={rom}'],capture_output=True,text=True,timeout=180)
            if expected is None:
                assert result.returncode==0 and 'PASS ATC1 real CPU transport' in result.stdout,(result.returncode,result.stdout,result.stderr)
                print(result.stdout.strip())
            else:
                assert result.returncode!=0 and expected in result.stdout,(expected,result.returncode,result.stdout,result.stderr)
                print('PASS compiling mutation rejected:',expected)
        run(src,None)
        mutations=[
          ('armed<=0;bound<=0;pin<=0;','armed<=1;bound<=0;pin<=0;','cold reset cannot reuse asserted lease'),
          ('req_pages!=1||req_digest!=pin','req_digest!=pin','typed response'),
          ('req_pages!=1||req_digest!=pin','req_pages!=1','typed response'),
          ("req_word[15]&&req_word[15:13]!=3'b111","1'b0",'typed response'),
          ('&&trusted_digest==pin&&','&&','authority loss blocks immediately'),
          ('if(!active)begin bound<=0;pin<=0;end','if(!active)begin bound<=bound;pin<=pin;end','restoring pin with stale raw lease cannot reactivate'),
          ('&&classic_mode&&trusted_digest','&&trusted_digest','authority loss blocks immediately'),
          ("if(classic_mode&&trusted_digest!=0)","if(classic_mode)",'zero trusted digest refused')]
        for old,new,message in mutations:
            assert original.count(old)==1,(old,original.count(old))
            mutant=d/'mutant.sv';altered=original.replace(old,new)
            if message=='zero trusted digest refused':
                # Both zero-pin guards are intentionally redundant.
                assert altered.count('&&pin!=0')==1
                altered=altered.replace('&&pin!=0','')
            mutant.write_text(altered)
            run(mutant,message)
if __name__=='__main__':main()
