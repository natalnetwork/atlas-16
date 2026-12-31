"""Compiled query omissions must expose a detectable denial failure."""
import argparse,hashlib,json
from pathlib import Path
from unittest.mock import patch
from test_atlas_atx3_file_status import builds,program
from test_atlas_atx3_file_begin import launch
import atlas_atx3_file_status as Q
from atlas_dos_metadata import check_ne,branch_equal

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 old=Q.query;results={}
 for name,omit,mutate in (
  ('foreign-owner',branch_equal(Q.BOWNER,Q.ACTIVE,Q.DENY),{3660:9}),
  ('foreign-mode',branch_equal(Q.BMODE,2805,Q.DENY),{3661:2}),
  ('no-grant',check_ne(3254,1,Q.DENY),{3254:0}),
 ):
  def changed():
   s=old();assert s.count(omit)==1
   return s.replace(omit,'',1)
  with patch.object(Q,'query',changed):lop=builds(a.font)
  m,s=launch(program([0]),lop);assert s=='STARTED'
  m.ram[3659]=2;m.ram[3660]=8;m.ram[3661]=1
  for x,v in mutate.items():m.ram[x]=v
  s,n=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP','DOS_OWNER_STOP'))
  # This is deliberately wrong: the mutant returns unrelated protected
  # state and commits a frame, meaning the production negative case
  # (which demands denied result) must reject the mutant.
  assert s=='SHELL_APP_KEY_DONE' and m.ram[2804]==1 and m.banks[208+m.ram[2806]][64]==2,(name,s,m.ram[2804])
  results[name]={'sha':hashlib.sha256(lop[0]).hexdigest(),'would_accept':True,'retired':n}
  print('REJECT mutation',name,flush=True)
 if a.report:a.report.write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
