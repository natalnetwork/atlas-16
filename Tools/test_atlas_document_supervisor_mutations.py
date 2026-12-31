"""Both AFSM v2 and independent actual guard reject compiling mutations."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 script=ROOT/'Tools/test_atlas_document_supervisor_mmio.py'
 cases=[]
 for source in ('authority','supervisor'):
  for label,before in [('h','adw_h_quiescent&&'),('c','adw_c_quiescent_host&&'),('composite','&&document_quiescent')]:
   cases.append((source, label,before,''))
 cases.extend([('authority','code-fault','&&(DOCUMENT_PROFILE==0||!document_code_fault)',''),
 ('supervisor','profile-version','DOCUMENT_PROFILE==1?32\'d2:32\'d1',"32'd1"),
 ('supervisor','status-swap','document_quiescent,adw_c_quiescent_host,adw_h_quiescent','document_quiescent,adw_h_quiescent,adw_c_quiescent_host')])
 with tempfile.TemporaryDirectory() as td:
  test=['python',str(script),'--iverilog-root',str(a.iverilog_root.resolve())]
  subprocess.run(test,check=True)
  for source,label,before,after in cases:
   p=ROOT/'Hardware'/('atlas_file_board_authority.sv' if source=='authority' else 'atlas_file_supervisor_mmio.sv')
   text=p.read_text();assert text.count(before)==1,(source,label,text.count(before))
   m=Path(td)/(source+'-'+label+'.sv');m.write_text(text.replace(before,after,1))
   result=subprocess.run(test+['--'+source,str(m)],capture_output=True,text=True)
   assert result.returncode!=0 and 'FATAL:' in result.stdout,(source,label,result.stdout,result.stderr)
   print('REJECT',source,label)
  print(f'PASS {len(cases)} compiled independent document supervisor mutations rejected')
if __name__=='__main__':main()
