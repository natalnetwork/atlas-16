"""Relative HPS witness window, actual CDC, C client and composition.
No physical mapping or board permission; fixtures drive trusted contexts.
"""
import argparse,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 mailbox=hw/'atlas_ne2000_cdc_mailbox.sv';cdc=hw/'atlas_native_doc_witness_cdc.sv';src=hw/'atlas_native_doc_witness_window.sv';tb=hw/'tb_atlas_native_doc_witness_window.sv'
 def compile(source,exe,h=7,c=5):
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',tb.stem,f'-P{tb.stem}.H_HALF={h}',f'-P{tb.stem}.C_HALF={c}','-o',str(exe),str(mailbox),str(cdc),str(source),str(tb)],check=True)
 def run(args,ok=True):
  r=subprocess.run(args,capture_output=True,text=True)
  if ok:assert r.returncode==0,(r.stdout,r.stderr)
  else:assert r.returncode!=0 and ('FAIL' in r.stdout or 'AssertionError' in r.stderr),(r.stdout,r.stderr)
  return r.stdout+r.stderr
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);exe=d/'window';rtl=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
  for h,c in [(7,5),(3,11),(13,2),(5,5),(2,19),(17,3)]:
   compile(src,exe,h,c);print(run(rtl).strip())
  mutations=[
   ('wrong-ack','&&avs_writedata==qnonce',''),
   ('busy-go','avs_address==GO&&ready&&','avs_address==GO&&context_live&&'),
   ('access-mask','if(accessible&&avs_read&&!avs_write&&','if(avs_read&&!avs_write&&'),
   ('access-loss-fault','if(bad_write||(state!=IDLE&&!h_access))','if(bad_write)'),
   ('no-drain','(ack||withdraw)&&(state==WAIT_REPLY||state==RESULT)','ack&&(state==WAIT_REPLY||state==RESULT)'),
   ('partial-go','avs_write&&!avs_read&&avs_byteenable==4\'b1111','avs_write&&!avs_read'),
   ('zero-go','&&avs_writedata!=0',''),
   ('dual-go','avs_write&&!avs_read&&avs_byteenable','avs_write&&avs_byteenable'),
  ]
  text=src.read_text()
  for name,old,new in mutations:
   assert text.count(old)==1,(name,text.count(old))
   m=d/(name+'.sv');m.write_text(text.replace(old,new));compile(m,exe)
   out=run(rtl,False);print('REJECTED RTL',name,out.splitlines()[0])
  client=[sys.executable,str(ROOT/'Tools/test_atlas_native_doc_witness_client.py'),'--iverilog-root',str(iv)]
  print(run(client).strip())
  text=(ROOT/'Software/tools/atlas_native_doc_witness_client.c').read_text()
  mutations=[
   ('reserved','if(w[10]>>26)return false;','if(false)return false;'),
   ('sample-id','||id!=s->id',''),
   ('sample-state','||state!=s->phase',''),
   ('sample-version','||!r->version',''),
   ('capture-lock','||!r->exclusive||r->scrubbed','||r->scrubbed'),
   ('owner','!same(&r->ingress,&c->ingress)||',''),
   ('torn','memcmp(a,b,sizeof a)||',''),
   ('post-id','same_status(&before,&after)','same_status(&before,&before)'),
   ('post-live','||!live(c))goto fail;',' )goto fail;'),
   ('poison','||c->dead)return -1;',' )return -1;'),
   ('lost-ack','if(!wr(c,ACK,nonce)||!wait_ready(c)||!snapshot(c,&after)','(void)wr(c,ACK,nonce);if(!wait_ready(c)||!snapshot(c,&after)'),
  ]
  for name,old,new in mutations:
   assert text.count(old)==1,(name,text.count(old))
   m=d/(name+'.c');m.write_text(text.replace(old,new))
   out=run(client+['--source',str(m)],False);print('REJECTED C',name,next(t for t in reversed(out.splitlines()) if 'AssertionError' in t))
  subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_document_sender.py'),'--font',str(a.font.resolve()),'--iverilog-root',str(iv),'--adw1'],check=True)
 print('PASS exact ADW1 window/client composition, executable RTL and C mutants rejected')
if __name__=='__main__':main()
