"""Proposed ADW1 Qsys source only; preserve all prior components and map."""
import tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_file_admin_profile import derive as prior, MODULE as OLD
from prepare_file_document_qsys import derive,MODULE,INSTANCE,OFFSET,SPAN,review
def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);prior(d/'old');derive(d/'new')
  old=ET.parse(d/'old'/(OLD+'.qsys')).getroot();new=ET.parse(d/'new'/(MODULE+'.qsys')).getroot()
  assert OFFSET==0x40900 and SPAN==128 and review(old,new)
  assert not list((d/'new').glob('*.qpf')) and not list((d/'new').glob('*.qsf')) and not list((d/'new').glob('*board_top.sv'))
  for mode in ('wrong-offset','missing-reset','changed-prior','unexpected-export','unexpected-global'):
   r=ET.fromstring(ET.tostring(new))
   if mode=='wrong-offset':
    r.find(f"connection[@end='{INSTANCE}.slave']/parameter[@name='baseAddress']").set('value','0x40880')
   elif mode=='missing-reset':
    r.remove(r.find(f"connection[@kind='reset'][@start='hps_0.h2f_reset'][@end='{INSTANCE}.reset_sink']"))
   elif mode=='changed-prior':r.find("module[@name='hps_0']").set('enabled','0')
   elif mode=='unexpected-export':ET.SubElement(r,'interface',{'name':'raw_owner','internal':INSTANCE+'.device','type':'conduit','dir':'end'})
   else:ET.SubElement(r,'parameter',{'name':'unrelated'}).text='changed'
   try:review(old,r)
   except ValueError:pass
   else:raise AssertionError(mode)
  print('PASS exclusive source-only ADW1 Qsys derivation, five mutations rejected')
if __name__=='__main__':main()
