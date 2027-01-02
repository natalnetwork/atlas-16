#!/usr/bin/env python3
"""Real Hack CPU + opt-in Classic flat overlay, plus unchanged Hack+ replay."""
import argparse,subprocess,tempfile,sys,struct
from pathlib import Path
from test_atlas_instruction_overlay8 import fixture
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlas_classic_rom import stage,verify
from hackasm import first_pass,second_pass
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');a=p.parse_args()
    tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib),'-g2012'];vv=[str(tool/'bin/vvp'),'-M',str(lib)]
    source=ROOT/'Hardware/atlas_instruction_overlay.sv';original=source.read_text();cpu=ROOT/'Hardware/hack_cpu.sv';classic=ROOT/'Hardware/experimental/tb_atlas_classic_flat_overlay.sv'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/'sim.vvp'
        def run(src,tb,top,*extra,expect=True):
            subprocess.run([*cc,'-s',top,'-o',str(out),str(src),str(cpu),str(tb)],check=True,capture_output=True,text=True)
            r=subprocess.run([*vv,str(out),*extra],capture_output=True,text=True,timeout=180)
            if expect:
                assert r.returncode==0 and 'PASS' in r.stdout,(r.returncode,r.stdout,r.stderr)
                print(r.stdout.strip())
            else:
                assert r.returncode!=0 and 'FATAL' in r.stdout,(r.returncode,r.stdout,r.stderr)
        # Original Hack assembly assembled to a real .hack input, including
        # high ROM and 0x7fff. The file-only builder then packs the exact
        # little-endian payload consumed by the RTL fixture.
        words=[0]*32768
        def at(addr,source_text):
            lines=source_text.splitlines()
            code=[int(x,2) for x in second_pass(lines,first_pass(lines))]
            words[addr:addr+len(code)]=code
        at(0,"@24576\n0;JMP")
        at(24576,"@KBD\nD=M\n@SCREEN\nM=D\n@12345\nD=A\n@16\nM=D\n@32767\n0;JMP")
        at(32767,"@321")
        hack=d/'classic.hack';hack.write_text(''.join(f'{w:016b}\n' for w in words))
        meta=stage(hack,d/'classic');payload=(d/'classic/classic.bin').read_bytes()
        assert verify(payload,meta['sha256']) and meta['program_words']==32768
        classic_hex=d/'classic.hex';classic_hex.write_text(''.join(f'{w:04x}\n' for w, in struct.iter_unpack('<H',payload)))
        print('Standard .hack packed and verified',meta['sha256'])
        run(source,classic,'tb_atlas_classic_flat_overlay',f'+fixture={classic_hex}')
        plus=d/'plus.sv';s=(ROOT/'Hardware/tb_atlas_instruction_overlay8_cpu.sv').read_text()
        assert s.count('atlas_instruction_overlay #(.MAX_PAGES(8))')==1
        plus.write_text(s.replace('atlas_instruction_overlay #(.MAX_PAGES(8))','atlas_instruction_overlay #(.MAX_PAGES(8),.ALLOW_CLASSIC_FLAT(1))'))
        rom=d/'image.hex';rom.write_text(''.join(f'{word:04x}\n' for word in fixture()))
        run(source,plus,'tb_atlas_instruction_overlay8_cpu',f'+fixture={rom}')
        mutants=[
          ('multi-page Classic','(ALLOW_CLASSIC_FLAT&&!hack_plus&&load_pages!=1)','(1\'b0)'),
          ('ignore candidate mode','!ALLOW_CLASSIC_FLAT||candidate_plus==hack_plus','1\'b1'),
          ('ignore published mode','!ALLOW_CLASSIC_FLAT||published_plus==hack_plus','1\'b1'),
          ('no write qualification','wire write_enable=!rst&&host_hold&&load_active&&!verify_pending&&mode_candidate_ok&&','wire write_enable=!rst&&host_hold&&load_active&&!verify_pending&&'),
          ('allow stale image after mode returns','||(image_ready&&!mode_published_ok)',''),
          ('allow Classic bank/IRQ side effects','||!hack_plus)begin',' )begin')]
        for name,old,new in mutants:
            assert original.count(old)==1,(name,original.count(old))
            f=d/'mutant.sv';f.write_text(original.replace(old,new))
            run(f,classic,'tb_atlas_classic_flat_overlay',f'+fixture={classic_hex}',expect=False);print('PASS compiling mutation rejected:',name)
if __name__=='__main__':main()
