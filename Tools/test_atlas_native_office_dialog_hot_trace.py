"""Independent RTL replay of actual native ordinary key/metadata events."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('trace',nargs='+',type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_atlas_office_dialog_hot_trace'
 with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'sim';params=None
    for trace in a.trace:
        meta=json.loads(Path(str(trace)+'.json').read_text())
        if params is None:
            params=meta['params']
            subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,*[f'-P{top}.{k}={v}'for k,v in params.items()],'-o',str(exe),*[str(hw/x)for x in ('atlas_native_office_intent_scope.sv','atlas_office_dialog_hot_scope.sv',top+'.sv')]],check=True)
        assert params==meta['params'];case=meta['case'];good=int(case in ('normal','save','empty'));fault=int(case=='bad-meta');refused=int(case=='refused')
        run=[str(iv/'bin/vvp'),'-M',str(libs),str(exe),f'+trace={trace}',f'+good={good}',f'+fault={fault}',f'+refused={refused}',*[f'+{k}={meta[k]}'for k in ('serial','owner','seq','profile','mode','bank','save','rows')]]
        result=subprocess.run(run,capture_output=True,text=True);print(case,result.stdout.strip(),flush=True)
        if result.returncode:raise AssertionError(result.stderr)
if __name__=='__main__':main()
