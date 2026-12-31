"""Functional mutations in private capture wire and durable supervisor route."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 src=ROOT/'Software/tools';wire=(src/'atlas_native_doc_wire.c').read_text();sup=(src/'atlas_file_supervisor.c').read_text()
 cases=[('wire-crc',wire,'u32(in+560)!=crc32(in,560)||','',False),('wire-pad',wire,'(c!=10&&(c<32||c>126)):c!=0','(c!=10&&(c<32||c>126)):0',False),('wire-witness',wire,'!CRYPTO_memcmp(r->writer_digest,s->writer,32)&&','',False),('wire-post-block',wire,'        if(!observe(s,&o)||!ready(s,&o,v,f,length))goto fail;','',False),('wire-release-scrub',wire,'r->marker==0&&r->frozen==0&&r->scrubbed==1&&','r->marker==0&&r->frozen==0&&',False),
        ('sup-active-fwr',sup,'ok=live(s)&&atlas_durable_capture_idle(s->durable,&s->ingress)&&','ok=live(s)&&',True),('sup-active-capture',sup,'ok=(!s->doc_configured||s->doc.idle(s->doc.context)==1)&&live(s)&&','ok=live(s)&&',True),('sup-early-delivery',sup,'phase(s,&r,SUP_READY,s->last_id,r.cpu_words,62,0))return 0;','phase(s,&r,SUP_READY,s->last_id,r.cpu_words,62,0))return 1;',True),('sup-fence-no-revoke',sup,'    if(s->doc_configured)s->doc.revoke(s->doc.context);\n    /* Withdrawal','    /* Withdrawal',True)]
 with tempfile.TemporaryDirectory() as td:
  for name,base,old,new,route in cases:
   assert base.count(old)==1,(name,base.count(old));file=Path(td)/(name+'.c');file.write_text(base.replace(old,new,1));test=ROOT/'Tools'/('test_atlas_native_doc_route.py' if route else 'test_atlas_native_doc_wire.py');cmd=['python',str(test),'--font',str(a.font.resolve()),'--sup-source' if route else '--source',str(file)]
   if route:cmd+=['--iverilog-root',str(a.iverilog_root.resolve())]
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
   if r.returncode==0 or 'AssertionError' not in r.stderr or 'CalledProcessError' in r.stderr:raise AssertionError((name,r.returncode,r.stdout,r.stderr))
   print('REJECT',name,r.stderr.splitlines()[-1],flush=True)
 print('PASS',len(cases),'compiled functional wire/route mutations rejected')
if __name__=='__main__':main()
