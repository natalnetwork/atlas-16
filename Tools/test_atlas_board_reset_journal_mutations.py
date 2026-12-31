"""Compile plausible journal reset-binding defects; real POSIX-only tests."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.parse_args();src=(ROOT/'Software/tools/atlas_file_journal.c').read_text()
 cases=[
 ('replay-event','&&r->event<=prior.receipt.event','&&0'),
 ('replay-boot','if(prior.boot>=j->s.boot)return AJ_STALE;','if(0)return AJ_STALE;'),
 ('bitstream-pin','||memcmp(r->bitstream,expected_bitstream,32)',''),
 ('map-pin','memcmp(r->qsys_map,expected_qsys_map,32)||',''),
 ('zero-event','return r->event&&!zero(r->kernel_boot,16)','return !zero(r->kernel_boot,16)'),
 ('zero-session','&&!zero(r->exclusive_session,16)',''),
 ('late-create','j->s.boot!=1||j->s.serial||j->s.phase!=AJ_CLEAR||','j->s.serial||j->s.phase!=AJ_CLEAR||'),
 ('stale-main','if(!main_marker_matches(j)||!absent(j->dir,BOARD_TEMP))','if(!absent(j->dir,BOARD_TEMP))'),
 ('lost-sidecar','!board_marker(j->dir,readback)||memcmp(readback,b->wire,BOARD_WIRE)||',''),
 ('torn-live','memcmp(readback,b->wire,BOARD_WIRE)||!board_observed(b,0)','memcmp(readback,b->wire,BOARD_WIRE)'),
 ('nonsticky','b->lost=true;return false;','return false;'),
 ('no-fresh-recheck','||!board_observed(b,1))goto fail;\n    if(create)','||!board_observed(b,0))goto fail;\n    if(create)'),
 ]
 with tempfile.TemporaryDirectory() as td:
  for name,old,new in cases:
   assert src.count(old)==1,(name,src.count(old))
   f=Path(td)/(name+'.c');text=src.replace(old,new,1)
   # Keep local readback buffer referenced in the omission mutant so
   # the failure must be behavioral, not an unused-variable warning.
   if name=='lost-sidecar':text=text.replace('uint8_t readback[BOARD_WIRE];','uint8_t readback[BOARD_WIRE];(void)readback;',1)
   f.write_text(text)
   r=subprocess.run(['python',str(ROOT/'Tools/test_atlas_board_reset_journal.py')],env=dict(os.environ,ATLAS_RESET_JOURNAL_SOURCE=str(f)),capture_output=True,text=True,timeout=60)
   assert r.returncode and 'FAIL:' in r.stderr and 'error:' not in r.stderr,(name,r.stdout[-2000:],r.stderr[-2000:])
   print('REJECT',name,flush=True)
 print(f'PASS {len(cases)} compiled reset-journal defects rejected')
if __name__=='__main__':main()
