#!/usr/bin/env python3
"""Exact Qsys and native image source variations, independent Hack instruction oracle."""
import tempfile,hashlib,struct,xml.etree.ElementTree as ET
from pathlib import Path
from atlas_45mhz_profile import retime_qsys,review_qsys,retime_rom,clock_contract
from prepare_file_document_qsys import derive, MODULE
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from hack_ref import Hack
FREQ_FIELDS={('ILC','CLOCK_RATE'),('button_pio','clockRate'),('clk_0','clockFrequency'),('dipsw_pio','clockRate'),('hps_0','F2H_AXI_CLOCK_FREQ'),('hps_0','F2H_SDRAM0_CLOCK_FREQ'),('hps_0','H2F_AXI_CLOCK_FREQ'),('hps_0','H2F_LW_AXI_CLOCK_FREQ'),('jtag_uart','clkFreq'),('led_pio','clockRate')}
class Oracle(Hack):
 def __init__(self):super().__init__();self.mem={};self.writes=[]
 def read(self,a):return self.mem.get(a&0x7fff,0)
 def write(self,a,v):self.mem[a&0x7fff]=v&0xffff;self.writes.append((a&0x7fff,v&0xffff))
def boot_words():
 font=Path(__file__).resolve().parents[2]/'toolchain/fonts-bookworm/usr/share/fonts/truetype/freefont/FreeSans.ttf'
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,writer_capture_candidate=True,writer_wire_candidate=True)
 raw,_,labels,report,_=build_rom(profile_source(font,True),**opts)
 assert hashlib.sha256(raw).hexdigest()=='e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7'
 return raw,labels
def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);derive(d/'source');old=ET.parse(d/'source'/(MODULE+'.qsys')).getroot();new=retime_qsys(old);assert review_qsys(old,new)
  def inv(r):return {(m.get('name'),p.get('name')):p.get('value') for m in r.findall('module') for p in m.findall('parameter')}
  a,b=inv(old),inv(new);assert set(a)==set(b) and {k for k in a if a[k]!=b[k]}==FREQ_FIELDS and all(a[k]=='50000000' and b[k]=='45000000' for k in FREQ_FIELDS)
  assert b['hps_0','MEM_CLK_FREQ']=='400.0' and b['hps_0','REF_CLK_FREQ']=='25.0'
  for mutation in ('DDR','bridge','connection','pin','frequency','original'):
   altered=ET.fromstring(ET.tostring(new));source=ET.fromstring(ET.tostring(old))
   if mutation=='DDR':altered.find("module[@name='hps_0']/parameter[@name='MEM_CLK_FREQ']").set('value','360.0')
   elif mutation=='bridge':altered.find("module[@name='hps_0']").set('enabled','0')
   elif mutation=='connection':altered.remove(altered.find("connection[@kind='clock']"))
   elif mutation=='pin':altered.append(ET.Element('interface',{'name':'raw_pin'}))
   elif mutation=='frequency':altered.find("module[@name='clk_0']/parameter[@name='clockFrequency']").set('value','40000000')
   else:source.find("module[@name='clk_0']/parameter[@name='clockFrequency']").set('value','40000000')
   try:review_qsys(source,altered)
   except ValueError:pass
   else:raise AssertionError(mutation)
  raw,labels=boot_words();patched=retime_rom(raw);a,b=struct.unpack('<90112H',raw),struct.unpack('<90112H',patched)
  assert [(i,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y]==[(1170,15536,20536),(6011,25000,22500),(65877,15536,20536),(68270,15536,20536)]
  assert labels['KERNEL_START']==[None,1154] and labels['SHELL_BEEP']==[None,5961]
  for i in [0,1170,6011,65877,68270,90111]:
   bad=bytearray(raw);bad[2*i]^=1
   try:retime_rom(bytes(bad))
   except ValueError:pass
   else:raise AssertionError(i)
  for bad in (raw[:-2],patched):
   try:retime_rom(bad)
   except ValueError:pass
   else:raise AssertionError('bad ROM accepted')
  # Independently execute exact native instructions that calculate/write timer
  # and sound registers, not the transformed immediates alone.
  for words,reload,halfperiod in ((a,49999,25000),(b,44999,22500)):
   c=Oracle();c.pc=1170
   while c.pc!=1177:c.step(words[c.pc])
   assert (25633,reload) in c.writes and (25635,1) in c.writes,c.writes
   c=Oracle();c.pc=6011
   while c.pc!=6016:c.step(words[c.pc])
   assert any(addr==25344 and v==halfperiod for addr,v in c.writes),c.writes
   # Actual overlay guard instructions: map physical page slot to logical 4K overlay.
   for pos in (65877,68270):
    g=Oracle();g.mem[25633]=reload;g.pc=pos%8192
    for word in words[pos:pos+4]:g.step(word)
    assert g.d==0, (pos,g.d)
    g=Oracle();g.mem[25633]=reload+1;g.pc=pos%8192
    for word in words[pos:pos+4]:g.step(word)
    assert g.d!=0,(pos,g.d)
  c=clock_contract();assert c['timer_reload']==44999 and c['physical_access_allowed'] is False
  print('PASS ten exact Qsys changes, six invalid Qsys mutations, four exact ROM word changes, eight invalid ROM variants; actual timer/BEEP/guard instruction checks')
if __name__=='__main__':main()
