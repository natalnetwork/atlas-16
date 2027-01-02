"""Reject compiling weakened private office wire authority/ordering checks."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);p.add_argument('--native-streams',nargs=3,type=Path,required=True);a=p.parse_args()
    src=(ROOT/'Software/tools/atlas_office_wire.c').read_text()
    mutations=(
      ('owner','o->ingress.owner==s->ingress.owner&&','1&&'),
      ('receipt','receipt_equal(&o->receipt,&s->receipt)&&','(receipt_equal(&o->receipt,&s->receipt)||1)&&'),
      ('ROM','!CRYPTO_memcmp(o->rom,s->rom,32)&&','1&&'),
      ('post-copy witness','if(!observe(s,&o)||!ready(s,&o,off,k))goto fail;','if(0&&(!observe(s,&o)||!ready(s,&o,off,k)))goto fail;'),
      ('tail','||!zero(in+48+k,512-k)',''),
      ('session high-water','||id<=s->high_session',''),
      ('delivery','if(released(s,&o,AOW_RELEASE)||released(s,&o,AOW_DRAINING)){s->busy=0;return FWR_INCOMPLETE;}','if(0&&(released(s,&o,AOW_RELEASE)||released(s,&o,AOW_DRAINING))){s->busy=0;return FWR_INCOMPLETE;}'),
      ('ready offset','&&o->offset==off&&o->count==count','&&(o->offset==off||1)&&o->count==count'))
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'mutant.c'
        for name,before,after in mutations:
            assert src.count(before)==1
            path.write_text(src.replace(before,after,1))
            q=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_office_wire.py'),str(a.sheet),str(a.db),str(a.db2),'--native-streams',*map(str,a.native_streams)],
                env={**os.environ,'ATLAS_OFFICE_WIRE_SOURCE':str(path)},capture_output=True,text=True,timeout=90)
            assert q.returncode and 'AssertionError' in q.stderr and 'error:' not in q.stderr,(name,q.stdout,q.stderr)
            print('PASS compiling office wire mutation rejected:',name)
if __name__=='__main__':main()
