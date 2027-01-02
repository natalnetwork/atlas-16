"""Reject compiling weakened trusted office jobs over actual RTL mailbox."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);p.add_argument('--native-streams',nargs=3,type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args()
    src=(ROOT/'Software/tools/atlas_office_route.c').read_text()
    mutations=(
      ('session binding','||u16(in+32)!=r->job.session',''),
      ('epoch binding','||epoch!=r->epoch',''),
      ('receipt binding','||!receipt_same(prior,&r->receipt)','||(!receipt_same(prior,&r->receipt)&&0)'),
      ('job-only guest AFW','return r->executing&&atlas_office_wire_phase_get(r->wire)==AOW_EMPTY;','return atlas_office_wire_phase_get(r->wire)==AOW_EMPTY;'),
      ('extension','&&!memcmp(n+i-4,profile==AOI_SHEET01?".ASH":".ADB",4)','&&(profile||1)'),
      ('terminal no replay','if(r->terminal)return FWR_TERMINAL;','if(0&&r->terminal)return FWR_TERMINAL;'),
      ('independent drain','int c=r->finish?r->finish(r->finish_context):atlas_sup_finish(r->sup);','int c=SUP_OK;'))
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'mutant.c'
        for name,before,after in mutations:
            assert src.count(before)==1
            path.write_text(src.replace(before,after,1))
            q=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_office_route.py'),str(a.sheet),str(a.db),str(a.db2),'--native-streams',*map(str,a.native_streams),'--iverilog-root',str(a.iverilog_root)],
                env={**os.environ,'ATLAS_OFFICE_ROUTE_SOURCE':str(path)},capture_output=True,text=True,timeout=180)
            assert q.returncode and 'AssertionError' in q.stderr and 'error:' not in q.stderr,(name,q.stdout,q.stderr)
            print('PASS compiling office route mutation rejected:',name,flush=True)
if __name__=='__main__':main()
