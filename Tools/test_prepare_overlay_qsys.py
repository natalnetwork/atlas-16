#!/usr/bin/env python3
"""Source-only Qsys derivation: independent expectations; no Quartus."""
from pathlib import Path
import tempfile,hashlib,xml.etree.ElementTree as ET,re,json,subprocess
from prepare_hps_ddr import derive as original_profile
from prepare_overlay_qsys import derive

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
IN='Input';OUT='Output'
EXPECTED={
 'clock_sink':{'h_clk':('clk',IN,1)},
 'reset_sink':{'reset':('reset',IN,1)},
 'device_clock':{'d_clk':('clk',IN,1)},
 'slave':{'h_avs_address':('address',IN,6),'h_avs_read':('read',IN,1),
          'h_avs_write':('write',IN,1),'h_avs_byteenable':('byteenable',IN,4),
          'h_avs_writedata':('writedata',IN,32),'h_avs_readdata':('readdata',OUT,32),
          'h_avs_waitrequest':('waitrequest',OUT,1)},
 'device_link':{'d_avs_address':('address',OUT,6),'d_avs_read':('read',OUT,1),
          'd_avs_write':('write',OUT,1),'d_avs_byteenable':('byteenable',OUT,4),
          'd_avs_writedata':('writedata',OUT,32),'d_avs_readdata':('readdata',IN,32),
          'd_avs_waitrequest':('waitrequest',IN,1),'target_lease_valid':('lease_valid',OUT,1),
          'd_drained':('drained',OUT,1),'d_session_ready':('session_ready',OUT,1)},
 'supervisor':{'lease_request':('lease_request',IN,1)},
 'host_status':{'h_protocol_fault':('protocol_fault',OUT,1),'h_armed':('armed',OUT,1),
          'h_drained':('drained',OUT,1)}
}
PROPS={
 'slave':{'addressUnits':'WORDS','addressAlignment':'NATIVE','associatedClock':'clock_sink',
          'associatedReset':'reset_sink','maximumPendingReadTransactions':'0',
          'maximumPendingWriteTransactions':'0','readLatency':'0',
          'readWaitTime':'0','writeWaitTime':'0'},
 'reset_sink':{'associatedClock':'clock_sink','synchronousEdges':'DEASSERT'},
 'device_link':{'associatedClock':'device_clock'},
 'supervisor':{'associatedClock':'device_clock'},
 'host_status':{'associatedClock':'clock_sink','associatedReset':'reset_sink'}
}
def filehashes(path):return {str(p.relative_to(path)):hashlib.sha256(p.read_bytes()).hexdigest() for p in path.rglob('*') if p.is_file()}
def main():
 with tempfile.TemporaryDirectory() as td:
  r=Path(td);base=r/'ordinary';candidate=r/'overlay'
  original_profile(base,True);old=filehashes(base);derive(candidate)
  assert filehashes(base)==old,'default source mutated'
  q=ET.parse(candidate/'atlas_overlay_hps.qsys').getroot()
  b=ET.parse(base/'atlas_ddr_hps.qsys').getroot()
  for name in ('hps_0','mm_bridge_0','ddr_guard','extended_mailbox','clk_0'):
   assert ET.tostring(q.find(f'module[@name="{name}"]'))==ET.tostring(b.find(f'module[@name="{name}"]'))
  extras=[c for c in q.findall('connection') if c.get('end','').startswith('overlay_ingress.')]
  assert {(c.get('kind'),c.get('start'),c.get('end')) for c in extras}=={
   ('avalon','hps_0.h2f_lw_axi_master','overlay_ingress.slave'),
   ('clock','clk_0.clk','overlay_ingress.clock_sink'),
   ('reset','clk_0.clk_reset','overlay_ingress.reset_sink'),
   ('reset','hps_0.h2f_reset','overlay_ingress.reset_sink')}
  c=next(c for c in extras if c.get('kind')=='avalon')
  assert int(c.find('parameter[@name="baseAddress"]').get('value'),0)==0x40000
  assert [ET.tostring(c) for c in q.findall('connection') if c not in extras]==[ET.tostring(c) for c in b.findall('connection')]
  assert q.find('module[@name="overlay_ingress"]').get('kind')=='atlas_overlay_register_cdc'
  exports={i.get('name'):(i.get('internal'),i.get('type')) for i in q.findall('interface')}
  assert {k:v for k,v in exports.items() if k.startswith('overlay_')}=={
   'overlay_device_clk':('overlay_ingress.device_clock','clock'),
   'overlay_device':('overlay_ingress.device_link','conduit'),
   'overlay_supervisor':('overlay_ingress.supervisor','conduit'),
   'overlay_host':('overlay_ingress.host_status','conduit')}
  assert not any(m.get('kind')=='altera_jtag_avalon_master' for m in q.findall('module'))
  assert [c.get('start') for c in q.findall('connection') if c.get('end')=='hps_0.f2h_sdram0_data']==['ddr_guard.ddr_master']
  assert not (candidate/'atlas_ddr_hps.qsys').exists()
  assert 'atlas_overlay_hps.qsys' in (candidate/'atlas_overlay_hps.qsf').read_text()
  assert not any(p.suffix in ('.sof','.rbf') for p in candidate.rglob('*'))
  ips=candidate/'ip'/'atlas_overlay_register_cdc'
  for name in ('atlas_overlay_register_cdc.sv','atlas_ne2000_cdc_mailbox.sv'):
   assert (ips/name).read_bytes()==(HW/name).read_bytes()
  # Static Tcl declarations are audited as data; not sourced or executed.
  t=(ips/'atlas_overlay_register_cdc_hw.tcl').read_text()
  ports={}
  for i,sig,role,d,w in re.findall(r'^add_interface_port\s+(\w+)\s+(\w+)\s+(\w+)\s+(Input|Output)\s+(\d+)\s*$',t,re.M):
   assert sig not in {s for x in ports.values() for s in x}
   ports.setdefault(i,{})[sig]=(role,d,int(w))
  assert ports==EXPECTED,(ports,EXPECTED)
  assert 'waitrequestAllowance' not in t  # Standard 25.1 metadata does not emit this default-zero property
  for i,props in PROPS.items():
   for k,v in props.items():assert re.search(rf'^set_interface_property {i} {k} {v}\s*$',t,re.M),(i,k,v)
  assert 'TOP_LEVEL atlas_overlay_register_cdc' in t and 'atlas_ne2000_cdc_mailbox.sv SYSTEM_VERILOG' in t
  # Tcl parser only: these stubs neither invoke Quartus nor claim its API
  # accepts the properties. Catch quoting/command syntax in our source.
  driver=r/'qsys-stub.tcl'
  driver.write_text('package provide qsys 25.1\n'+
    'foreach name {set_module_property add_fileset set_fileset_property add_fileset_file add_interface set_interface_property add_interface_port} {proc $name {args} {if {[llength $args] < 2} {error "short declaration"} }}\n'+
    'source [lindex $argv 0]\nputs "Tcl declarations parsed"\n')
  result=subprocess.run(['tclsh',str(driver),str(ips/'atlas_overlay_register_cdc_hw.tcl')],check=True,capture_output=True,text=True)
  assert result.stdout.strip()=='Tcl declarations parsed'

  # The hardware contract includes every named CDC port and nothing else.
  src=(HW/'atlas_overlay_register_cdc.sv').read_text().split(');',1)[0].split('module atlas_overlay_register_cdc(',1)[1]
  actual={}
  for d,w,names in re.findall(r'(input|output) logic\s*(\[\d+:\d+\])?\s*([\w,\s]+?)(?=,\s*(?:input|output) logic|$)',src,re.S):
   width=(int(w[1:].split(':')[0])-int(w.split(':')[1][:-1])+1) if w else 1
   for name in names.split(','):
    actual[name.strip()]=(d.capitalize(),width)
  declared={s:(d,w) for group in ports.values() for s,(_,d,w) in group.items()}
  assert actual==declared,(actual,declared)
  manifest=json.loads((candidate/'atlas_overlay_hps_source.json').read_text())
  assert manifest['physical_access_allowed'] is False and manifest['relative_offset_bytes']==0x40000 and manifest['span_bytes']==256
  assert 'physical_base' not in manifest
  before=filehashes(candidate)
  try:derive(candidate)
  except FileExistsError:pass
  else:raise AssertionError('overwrote output')
  assert filehashes(candidate)==before
  print('PASS source-only overlay Qsys derivative, protected topology, exact CDC port declarations, no overwrite')
if __name__=='__main__':main()
