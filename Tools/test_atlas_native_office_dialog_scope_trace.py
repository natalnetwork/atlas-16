"""Replay actual native ROM dialog retirement events into choice-scope RTL."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--results-dir',type=Path);p.add_argument('trace',nargs='+',type=Path);a=p.parse_args()
    iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_atlas_native_office_dialog_scope_trace'
    with tempfile.TemporaryDirectory() as td:
        executable=Path(td)/'sim';params=None
        for trace in a.trace:
            meta=json.loads(Path(str(trace)+'.json').read_text())
            if params is None:
                params=meta['parameters']
                subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,*[f'-P{top}.{k}={v}'for k,v in params.items()],'-o',str(executable),str(hw/'atlas_native_office_dialog_scope.sv'),str(hw/(top+'.sv'))],check=True)
            assert meta['parameters']==params
            revoked=int('close-owner' in trace.name)
            decisions=0 if not revoked and any(x in trace.name for x in ('owner','bad','unowned')) else 1
            result=subprocess.check_output([str(iv/'bin/vvp'),'-M',str(libs),str(executable),f'+trace={trace}',f'+decisions={decisions}',f'+revoked={revoked}',*[f'+{k}={meta[k]}'for k in ('serial','owner','profile','mode','bank','save','rows')]],text=True)
            print(result.strip())
            if a.results_dir and decisions and not revoked:
                lines=[x.removeprefix('PROPOSAL ') for x in result.splitlines() if x.startswith('PROPOSAL ')]
                assert len(lines)==1
                a.results_dir.mkdir(parents=True,exist_ok=True);(a.results_dir/(trace.name+'.result')).write_text(lines[0]+'\n'+meta['page_sha256']+'\n')
if __name__=='__main__':main()
