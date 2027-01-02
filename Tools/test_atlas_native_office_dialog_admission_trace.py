"""Actual functional native modal events into jointly wired RTL scopes."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--results-dir',type=Path);p.add_argument('--supervisor',action='store_true');p.add_argument('trace',nargs='+',type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_atlas_office_dialog_rearm_trace' if a.supervisor else 'tb_atlas_office_dialog_page_admission_trace'
 with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'sim';prior=None
    for trace in a.trace:
        meta=json.loads(Path(str(trace)+'.json').read_text());params={**meta['parameters'],**meta['admission_parameters']}
        if prior is None:
            prior=params
            subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,*[f'-P{top}.{k}={v}'for k,v in params.items()],'-o',str(exe),*[str(hw/x)for x in ('atlas_native_office_dialog_scope.sv','atlas_office_dialog_page_admission.sv',*(['atlas_office_dialog_rearm.sv'] if a.supervisor else []),top+'.sv')]],check=True)
        assert prior==params
        revoked=int('close-owner' in trace.name or 'owner' in trace.name);denied=1 if 'bad' in trace.name else 2 if 'unowned' in trace.name else 0
        decisions=int('close-owner' in trace.name or not (revoked or denied))
        result=subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(exe),f'+trace={trace}',f'+decisions={decisions}',f'+revoked={revoked}',f'+refused={denied}',*[f'+{k}={meta[k]}'for k in ('serial','owner','profile','mode','bank','save','rows','ticket','keyseq') if k in meta]],text=True,capture_output=True)
        out=result.stdout
        print(trace.name,out.strip())
        if result.returncode:raise AssertionError(result.stderr)
        if a.results_dir and decisions and not revoked:
            lines=[x.removeprefix('PROPOSAL ') for x in out.splitlines() if x.startswith('PROPOSAL ')]
            assert len(lines)==1
            a.results_dir.mkdir(parents=True,exist_ok=True);(a.results_dir/(trace.name+'.result')).write_text(lines[0]+'\n'+meta['page_sha256']+'\n'+json.dumps(dict(keyseq=meta.get('keyseq',9),ticket=meta['ticket']))+'\n')
if __name__=='__main__':main()
