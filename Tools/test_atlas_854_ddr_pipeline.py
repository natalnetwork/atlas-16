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
    p.add_argument('--shared',action='store_true',help='three frames through native text/real DDR graphics selector and 854 blitter')
    p.add_argument('--client-recovery',action='store_true',help='fourth frame proves CPU hold recovery without raster reset')
    p.add_argument('--real-sprites',action='store_true',help='actual 16-sprite tile DMA/cache/compositor every frame')
    a=p.parse_args()
    assert not a.client_recovery or a.shared
    assert not a.real_sprites or a.shared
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
            if a.shared:params += [f'-P{top}.CLIENT_RECOVERY={int(a.client_recovery)}',f'-P{top}.REAL_SPRITES={int(a.real_sprites)}',f'-P{top}.SHARED=1',f'-P{top}.FONT_FILE="{EXP/"atlas_native12x21.hex"}"']
            c=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,*params,'-o',str(out),*map(str,sources),str(EXP/(top+'.sv'))],stdout=log,stderr=subprocess.STDOUT)
            if c.returncode==0:c=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],stdout=log,stderr=subprocess.STDOUT,timeout=600)
        path.with_suffix('.exit').write_text(str(c.returncode)+'\n')
        text=path.read_text();passes=[x for x in text.splitlines() if x.startswith('PASS 854 DDR raster')]
        if c.returncode or len(passes)!=1 or 'FATAL:' in text:raise RuntimeError('failed '+str(path))
        fields=dict(x.split('=',1) for x in passes[0].split()[4:])
        assert tuple(int(fields[x]) for x in ('D','W','load','prefetch'))==case
        frames=(4 if a.client_recovery else 3) if a.shared else 1
        assert tuple(int(fields[x]) for x in ('pixels','misses','releases','video_req','video_words','video_native'))==(921600*frames,0,480*frames,6720*frames,204960*frames,13260*frames)
        if a.shared:assert f'PASS shared native 720p raster blank=921600 text={921600*(2 if a.client_recovery else 1)} graphics=921600' in text
        if a.real_sprites:assert 'PASS real sprite shared-bus hits=' in text
        return passes[0]
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for line in pool.map(run,cases):print(line,flush=True)
if __name__=='__main__':main()
