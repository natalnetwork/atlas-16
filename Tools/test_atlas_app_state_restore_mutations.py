"""Reject compiling weakened import validation and materialization."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);a=p.parse_args()
    full=(ROOT/'Software/tools/atlas_app_state_codec.c').read_text()
    split=full.index('static atlas_app_restore_result restore_fail');head,body=full[:split],full[split:]
    mutations=(
        ('discard reserved field','if(c[1])return restore_fail(AASC_LAYOUT);','if(0&&c[1])return restore_fail(AASC_LAYOUT);'),
        ('permit dangling child','if(fk[i]&&!parents[fk[i]-1])return restore_fail(AASC_RELATION);','if(0&&fk[i]&&!parents[fk[i]-1])return restore_fail(AASC_RELATION);'),
        ('skip formula resolution','pass<9','pass<1'),
        ('alter literal pool','(uint16_t)(uint8_t)p->pool[i]','(uint16_t)((uint8_t)p->pool[i]^1u)'))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for name,before,after in mutations:
            assert body.count(before)==1
            path=d/'mutant.c';path.write_text(head+body.replace(before,after,1))
            q=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_app_state_restore.py'),str(a.sheet),str(a.db),str(a.db2)],
                env={**os.environ,'ATLAS_STATE_CODEC_SOURCE':str(path)},capture_output=True,text=True,timeout=120)
            assert q.returncode and ('AssertionError' in q.stderr or 'SIGABRT' in q.stderr) and 'error:' not in q.stderr,(name,q.stdout,q.stderr)
            print('PASS compiling restore mutation rejected:',name)
if __name__=='__main__':main()
