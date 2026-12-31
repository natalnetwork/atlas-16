"""Proposed relative ADW1 aperture against previously verified R8 metadata.
Read-only structural audit. Does not map/enable MMIO, generate Qsys, fit
or program hardware. No vendor metadata/source is redistributed.
"""
import argparse,hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
PIN="0075b38cb726aefd80bf29a89484807a5c24fb14079ab61ab223c4682909da4b"
OFFSET=0x40900
SPAN=128
EXISTING={"overlay_ingress.slave":(0x40000,256),"file_windows.afsb":(0x40400,1024),
          "file_windows.afge":(0x40800,128),"file_admin_window.slave":(0x40880,128)}
VIEWS=(("hps_0","h2f_lw_axi_master"),("hps_0_bridges","h2f_lw"),("hps_0_arm_a9_0","altera_axi_master"),("hps_0_arm_a9_1","altera_axi_master"))
def need(cond,message):
 if not cond:raise ValueError(message)
def review(root):
 need(OFFSET%SPAN==0,"unaligned proposal")
 results={}
 for mod,iface in VIEWS:
  found=root.findall(f".//module[@name='{mod}']/interface[@name='{iface}']")
  need(len(found)==1,f"{mod}: missing/duplicate map view")
  blocks=found[0].findall("memoryBlock");base=0;container=None
  if mod.startswith("hps_0_arm"):
   containers=[b for b in blocks if b.findtext("name")=="hps_0_bridges.axi_h2f_lw"]
   need(len(containers)==1,f"{mod}: missing/duplicate LW container");container=containers[0]
   base=int(container.findtext("baseAddress"),0)
   need(int(container.findtext("span"),0)>=OFFSET+SPAN,f"{mod}: proposal outside LW container")
  names={}
  for b in blocks:
   if b is container:continue
   name=b.findtext("name");start=int(b.findtext("baseAddress"),0);span=int(b.findtext("span"),0)
   need(name not in names and span>0 and start>=0 and start+span<=1<<32,f"{mod}: invalid block")
   names[name]=(start,span)
   need(start+span<=base+OFFSET or start>=base+OFFSET+SPAN,f"{mod}: collision with {name}")
  for name,(offset,span) in EXISTING.items():
   need(names.get(name)==(base+offset,span),f"{mod}: prior aperture mismatch {name}")
  results[mod]={"existing_blocks":len(blocks),"existing_four_windows_exact":True,"proposed_overlap":False}
 return {"schema":"atlas-adw1-proposed-aperture-v1","existing_sopcinfo_sha256":PIN,
         "proposed_relative_offset_bytes":OFFSET,"proposed_span_bytes":SPAN,
         "views":results,"actual_adw1_mapping_present":False,
         "physical_access_allowed":False,"qsys_generation_fit_required":True}
def load(path):
 raw=path.read_bytes();need(hashlib.sha256(raw).hexdigest()==PIN,"not exact previously verified R8 evidence")
 need(b"<!DOCTYPE" not in raw and b"<!ENTITY" not in raw,"untrusted external declarations rejected")
 return ET.fromstring(raw)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('sopcinfo',type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 result=review(load(a.sopcinfo));s=json.dumps(result,indent=2,sort_keys=True)+'\n'
 if a.report:
  with a.report.open('x') as f:f.write(s)
 print(s,end='')
if __name__=='__main__':main()
