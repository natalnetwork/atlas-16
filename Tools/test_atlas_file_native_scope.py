"""Directed native scope mirror, exact ROM PC profile and rejected mutations."""
import argparse,hashlib,json,re,subprocess,tempfile
from pathlib import Path
from test_atlas_atx3_file_status import builds
ROOT=Path(__file__).resolve().parents[1]
ROLES={'ECHO_BEGIN_PC':'DOS2W_ECHO_BEGIN','ECHO_END_PC':'DOS2W_ECHO_END',
       'Y_ECHO_BEGIN_PC':'DOS2Y_ECHO_BEGIN','Y_ECHO_END_PC':'DOS2Y_ECHO_END','PENDING_PC':'DOS2O_PENDING'}
MUTATIONS={
 'unretired':('cpu_retire&&cpu_mem_write&&!bank_owned','cpu_mem_write&&!bank_owned'),
 'bank-write':('cpu_retire&&cpu_mem_write&&!bank_owned','cpu_retire&&cpu_mem_write'),
 'wrong-owner':('&&expected_owner!=0&&active_owner==expected_owner',''),
 'wrong-mode':('&&auth_mode==app_mode&&','&&'),
 'overlap':('&&overlap==0',''),
 'irq':('owner_live&&!irq_context','owner_live'),
 'file-page':('&&selected_page==5&&','&&'),
 'echo-pc':('&&cpu_pc<ECHO_END_PC',''),
 'job-marker':('&&mark==3&&job==1&&','&&mark==3&&'),
 'stage-marker':('&&mark==3&&job==1&&','&&job==1&&'),
 'pending-pc':('&&cpu_pc==PENDING_PC',''),
 'rom-trust':('rom_trusted&&hack_plus','hack_plus'),
 'reset-clear':('if(!trusted)begin','if(reset)begin'),
}
def run(iv,src):
 lib=iv/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'sim'
  c=subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_file_native_scope',str(ROOT/'Hardware/tb_atlas_file_native_scope.sv'),str(src),'-o',str(exe)],capture_output=True,text=True)
  assert c.returncode==0,(c.stdout,c.stderr)
  return subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],capture_output=True,text=True,timeout=20)
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();src=ROOT/'Hardware/atlas_file_native_scope.sv'
 r=run(iv,src);print(r.stdout,end='');assert r.returncode==0,r.stderr
 n=int(re.search(r'native scope (\d+) checks',r.stdout)[1])
 with tempfile.TemporaryDirectory() as td:
  original=src.read_text();rejected=[]
  for name,(before,after) in MUTATIONS.items():
   assert original.count(before)==1,(name,original.count(before))
   m=Path(td)/(name+'.sv');m.write_text(original.replace(before,after,1))
   r=run(iv,m);assert r.returncode!=0 and 'FATAL:' in r.stdout,(name,r.stdout,r.stderr)
   rejected.append(name);print('REJECT',name,r.stdout.splitlines()[0],flush=True)
 raw,labels,budget=builds(a.font)
 sha=hashlib.sha256(raw).hexdigest();assert sha=='9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b'
 roles={k:{'label':v,'page':labels[v][0],'pc':labels[v][1]} for k,v in ROLES.items()}
 for k in ('ECHO_BEGIN_PC','ECHO_END_PC','Y_ECHO_BEGIN_PC','Y_ECHO_END_PC'):
  assert roles[k]['page']==7 and roles[k]['pc']>=24576,roles
 report=dict(rom_sha=sha,rtl_sha=hashlib.sha256(src.read_bytes()).hexdigest(),checks=n,rejected_mutations=rejected,profile=roles,scope='independent authenticated ROM and CPU-local RAM contract; actual native test separate')
 print('PASS DOS2ad profile',report,flush=True)
 if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
