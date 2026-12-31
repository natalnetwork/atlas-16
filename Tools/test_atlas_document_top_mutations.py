"""Compiling fault injection into distinct document top route selection."""
import argparse,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'Hardware/atlas16_top.sv'
MUTANTS={
 'legacy-steals-document':('FILE_CONFIG_VALID && FILE_DOCUMENT_CANDIDATE==0)begin:file_candidate','FILE_CONFIG_VALID)begin:file_candidate'),
 'unknown-document-mode':('(FILE_DOCUMENT_CANDIDATE==1 && FILE_SERVICE_CANDIDATE!=0)','(FILE_DOCUMENT_CANDIDATE!=0 && FILE_SERVICE_CANDIDATE!=0)'),
 'ignore-adw-access':('.adw_access(FILE_ADW_H_ACCESS)',".adw_access(1'b1)"),
 'legacy-adw-cap-fabrication':('assign FILE_ADW_RDATA=0;assign FILE_ADW_WAIT=0;\n        assign FILE_ADW_H_QUIESCENT=0;', "assign FILE_ADW_RDATA=32'h31574441;assign FILE_ADW_WAIT=0;\n        assign FILE_ADW_H_QUIESCENT=0;"),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new) in MUTANTS.items():
   t=src.read_text();assert old in t;out=Path(td)/(name+'.sv');out.write_text(t.replace(old,new,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_document_top_candidate.py'),'--iverilog-root',str(a.iverilog_root.resolve()),'--top-source',str(out)],capture_output=True,text=True,timeout=120)
   assert r.returncode and 'FATAL:' in r.stdout and 'failed assertion' not in r.stderr,(name,r.stdout[-1000:],r.stderr[-1000:])
   print('PASS compiling top route mutant rejected',name,flush=True)
if __name__=='__main__':main()
