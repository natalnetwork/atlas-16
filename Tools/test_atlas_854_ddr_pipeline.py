#!/usr/bin/env python3
"""Actual 854 raster+row prefetch with real shared HPS guard and test native service."""
import argparse,subprocess,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
EXP=HW/'experimental'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
    p.add_argument('--case',action='append',default=[],help='D:W:LOAD:PREFETCH; default 4:2:2:0 and 14:2:2:0')
    p.add_argument('--outdir',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    a=p.parse_args()
    cases=[tuple(map(int,x.split(':'))) for x in (a.case or ['4:2:2:0','14:2:2:0'])]
    assert len(set(cases))==len(cases) and all(len(c)==4 and 0<=c[0]<=128 and 0<=c[1]<=6 and 0<=c[2]<=2 and c[3] in (0,1) for c in cases)
    a.outdir.mkdir(parents=True,exist_ok=False)
    tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    sources=[*sorted(x for x in HW.glob('*.sv') if not x.name.startswith('tb_')),*sorted(EXP.glob('atlas_*.sv'))]
    def run(case):
        top='tb_atlas_854_ddr_pipeline'
        path=a.outdir/('-'.join(map(str,case))+'.log')
        with tempfile.TemporaryDirectory() as d,path.open('x') as log:
            out=Path(d)/'ddr.vvp'
            params=[f'-P{top}.{k}={v}' for k,v in zip(('READ_DELAY','WAIT_CYCLES','LOAD','PREFETCH'),case)]
            c=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,*params,'-o',str(out),*map(str,sources),str(EXP/(top+'.sv'))],stdout=log,stderr=subprocess.STDOUT)
            if c.returncode==0:c=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],stdout=log,stderr=subprocess.STDOUT,timeout=600)
        path.with_suffix('.exit').write_text(str(c.returncode)+'\n')
        text=path.read_text();passes=[x for x in text.splitlines() if x.startswith('PASS 854 DDR raster')]
        if c.returncode or len(passes)!=1 or 'FATAL:' in text:raise RuntimeError('failed '+str(path))
        fields=dict(x.split('=',1) for x in passes[0].split()[4:])
        assert tuple(int(fields[x]) for x in ('D','W','load','prefetch'))==case
        assert tuple(int(fields[x]) for x in ('pixels','misses','releases','video_req','video_words','video_native'))==(921600,0,480,6720,204960,13260)
        return passes[0]
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for line in pool.map(run,cases):print(line,flush=True)
if __name__=='__main__':main()
