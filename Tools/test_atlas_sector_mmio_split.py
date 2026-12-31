"""R4 exact paired MMIO RTL, including rejected executable mutants."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verilator',required=True,type=Path);p.add_argument('--mutations',action='store_true');a=p.parse_args()
    hw=ROOT/'Hardware';top='tb_atlas_sector_mmio_split'
    original=(hw/'atlas_sector_transport.sv').read_text()
    assert '(!rst&&state==STAGE&&cpu_stage_write)' in original
    assert 'cpu_seen_index=SPLIT_CPU_STAGE ? cpu_stage_index : cpu_index' in original
    assert 'if(cpu_seen_fire)cpu_seen[cpu_seen_index]<=1;' in original
    variants=[('baseline',original)]
    if a.mutations:
        for name,old,new in [('bad-index','SPLIT_CPU_STAGE ? cpu_stage_index : cpu_index','SPLIT_CPU_STAGE ? 8\'b0 : cpu_index'),('drop-stage','(!rst&&state==STAGE&&cpu_stage_write)','(!rst&&cpu_stage_write)')]:
            assert original.count(old)==1;variants.append((name,original.replace(old,new,1)))
    for name,source in variants:
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);transport=d/'atlas_sector_transport.sv';transport.write_text(source)
            cmd=[str(a.verilator.resolve()),'--binary','--timing','-Wno-fatal','--top-module',top,'--Mdir',str(d/'obj'),'-j','4',str(transport),str(hw/'atlas_sector_mmio.sv'),str(hw/(top+'.sv'))]
            with (d/'compile.log').open('w') as f: r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=120)
            if r.returncode:raise RuntimeError((d/'compile.log').read_text()[-10000:])
            r=subprocess.run([str(d/'obj'/('V'+top))],capture_output=True,text=True,timeout=120)
            if name=='baseline':
                assert r.returncode==0,r.stdout+r.stderr;print(r.stdout,flush=True)
            else:
                assert r.returncode!=0 and 'transport difference' in r.stdout+r.stderr,(name,r.stdout,r.stderr)
                print('rejected executable mutation',name,flush=True)
if __name__=='__main__':main()
