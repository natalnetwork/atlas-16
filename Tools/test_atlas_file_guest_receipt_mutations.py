"""Reject deliberately wrong native receipt verification (assembled CPU ROM)."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(iv):
 s=(ROOT/'Tools/atlas_file_guest_receipt.asm').read_text()
 variants=[
 ('first magic','@17985\nD=D-A\n@FAIL\nD;JNE','@17985\nD=D-A\n@FAIL\nD=D'),
 ('second magic','@12626\nD=D-A\n@FAIL\nD;JNE','@12626\nD=D-A\n@FAIL\nD=D'),
 ('operation echo','@4098\nD=D-M\n@FAIL\nD;JNE','@4098\nD=D-M\n@FAIL\nD=D'),
 ('last owner echo','@4107\nD=D-A','@4106\nD=D-A'),
 ('code upper bound','@49\nD=D-A\n@FAIL\nD;JGT','@49\nD=D-A\n@FAIL\nD=D'),
 ('outcome bound','@6\nD=D-A\n@FAIL\nD;JGT','@6\nD=D-A\n@FAIL\nD=D'),
 ('state bound','@518\nD=D-A\n@FAIL\nD;JGT','@518\nD=D-A\n@FAIL\nD=D'),
 ('transaction high echo','@4109\nD=D-M\n@FAIL\nD;JNE','@4109\nD=D-M\n@FAIL\nD=D'),
 ('wrong CRC polynomial','@1217','@1216'),
 ('missing expected-zero check','(CRC_EXPECT_ZERO)\n@4507\nD=M\n@4506\nD=D&M\n@FAIL\nD;JNE','(CRC_EXPECT_ZERO)\n@4507\nD=M\n@4506\nD=D&M\n@FAIL\nD=D'),
 ('missing expected-one check','@FAIL\nD;JEQ\n@CRC_COMPARE_SHIFT','@FAIL\nD=D\n@CRC_COMPARE_SHIFT'),
 ]
 with tempfile.TemporaryDirectory() as td:
  for i,(name,old,new) in enumerate(variants):
   assert old in s
   p=Path(td)/f'm{i}.asm';p.write_text(s.replace(old,new,2 if name=='wrong CRC polynomial' else 1))
   r=subprocess.run(['python',str(ROOT/'Tools/test_atlas_file_guest_receipt.py'),'--iverilog-root',str(iv)],env=dict(os.environ,ATLAS_RECEIPT_SOURCE=str(p)),capture_output=True,text=True,timeout=180)
   assert r.returncode!=0 and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('PASS rejected native receipt mutant:',name,flush=True)
 print('PASS',len(variants),'assembled receipt mutants')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args();main(a.iverilog_root.resolve())
