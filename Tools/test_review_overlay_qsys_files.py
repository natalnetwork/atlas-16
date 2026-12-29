#!/usr/bin/env python3
"""Synthetic generated schema/HDL mutations, not vendor-generated evidence."""
import copy,shutil,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_overlay_qsys import derive
from test_prepare_overlay_qsys import EXPECTED,PROPS
from test_verify_hps_ddr_generated import fixture
from review_overlay_qsys_files import review_files

MODULE='atlas_overlay_hps'
INSTANCE='overlay_ingress'
ENDPOINT=INSTANCE+'.slave'
OFFSET=0x40000
SPAN=256
MAPS=[('hps_0','h2f_lw_axi_master'),('hps_0_bridges','h2f_lw'),('hps_0_arm_a9_0','altera_axi_master'),('hps_0_arm_a9_1','altera_axi_master')]
PREFIX={'device_clock':'overlay_device_clk','device_link':'overlay_device','supervisor':'overlay_supervisor','host_status':'overlay_host'}
KIND={'clock_sink':'clock_sink','device_clock':'clock_sink','reset_sink':'reset_sink','slave':'avalon_slave','device_link':'conduit_end','supervisor':'conduit_end','host_status':'conduit_end'}
def param(el,name,value):ET.SubElement(ET.SubElement(el,'parameter',name=name),'value').text=str(value)
def block(el,name,base,span):
 b=ET.SubElement(el,'memoryBlock')
 for n,v in [('name',name),('baseAddress',base),('span',span)]:ET.SubElement(b,n).text=str(v)
 return b
def port(el,role,d,w):
 p=ET.SubElement(el,'port')
 for n,v in [('role',role),('direction',d),('width',w)]:ET.SubElement(p,n).text=str(v)
def interface(r,m,i):return r.find(f".//module[@name='{m}']/interface[@name='{i}']")
def make(root):
 derive(root);gen=root/MODULE/'synthesis';sub=gen/'submodules';sub.mkdir(parents=True)
 m=root/(MODULE+'.sopcinfo');v=gen/(MODULE+'.v');fixture(m,v,None);r=ET.parse(m).getroot()
 r.set('name',MODULE);r.set('kind',MODULE)
 r.find("module[@name='extended_mailbox']").set('kind','atlas_hps_avalon_agent_pointer')
 for c in r.findall('connection'):
  for field in ('start','end'):
   old=c.get(field,'')
   if old.startswith('rom_loader.'):c.set(field,old.replace('rom_loader.','extended_mailbox.'))
  if c.get('end')=='extended_mailbox.slave':
   c.find('parameter[@name="baseAddress"]/value').text='0x9000'
 component=ET.SubElement(r,'module',name=INSTANCE,kind='atlas_overlay_register_cdc')
 for name,fields in EXPECTED.items():
  i=ET.SubElement(component,'interface',name=name,kind=KIND[name])
  for k,w in PROPS.get(name,{}).items():param(i,k,w)
  if name=='slave':
   for k,w in {'addressSpan':64,'bitsPerSymbol':8,'isBigEndian':'false','holdTime':0,'setupTime':0,'waitrequestAllowance':0}.items():param(i,k,w)
  for role,d,w in fields.values():port(i,role,d,w)
 for mod,iface in MAPS:
  i=interface(r,mod,iface);addr=OFFSET
  if mod.startswith('hps_0_arm_'):
   addr+=int(next(b for b in i.findall('memoryBlock') if b.findtext('name')=='hps_0_bridges.axi_h2f_lw').findtext('baseAddress'),0)
  block(i,ENDPOINT,addr,SPAN)
 c=ET.SubElement(r,'connection',kind='avalon',start='hps_0_bridges.h2f_lw',end=ENDPOINT);param(c,'baseAddress',OFFSET)
 for kind,start,end in [('clock','clk_0.clk',INSTANCE+'.clock_sink'),('reset','clk_0.clk_reset',INSTANCE+'.reset_sink'),('reset','hps_0_bridges.h2f_reset',INSTANCE+'.reset_sink')]:
  ET.SubElement(r,'connection',kind=kind,start=start,end=end)
 ET.ElementTree(r).write(m,encoding='utf-8')
 s=v.read_text().replace('atlas_ddr_hps',MODULE)
 header=s.split(');',1)[0].rstrip()
 overlay_ports=[]; wires=[]; cdc={'h_clk':'clk_clk','reset':'overlay_reset'}; inter={'clk_0_clk_clk':'clk_clk','overlay_ingress_reset_sink_reset_bridge_in_reset_reset':'overlay_reset'}
 for group,prefix in PREFIX.items():
  for sig,(role,d,w) in EXPECTED[group].items():
   n=prefix+'_'+role;overlay_ports.append(f'{d.lower()} wire '+(f'[{w-1}:0] ' if w>1 else '')+n);cdc[sig]=n
 for sig,(role,d,w) in EXPECTED['slave'].items():
  n='mm_interconnect_0_overlay_ingress_slave_'+role;cdc[sig]=n;inter['overlay_ingress_slave_'+role]=n
  wires.append('wire '+(f'[{w-1}:0] ' if w>1 else '')+n+';')
 hps={'h2f_rst_n':'hps_reset_n','h2f_lw_axi_clk':'clk_clk'}
 inter['hps_0_h2f_lw_axi_master_agent_clk_reset_reset_bridge_in_reset_reset']='hps_agent_reset'
 for p in interface(r,'hps_0','h2f_lw_axi_master').findall('port'):
  role=p.findtext('role');w=int(p.findtext('width'));n='hps_0_h2f_lw_axi_master_'+role
  hps['h2f_lw_'+role.upper()]=n;inter[n]=n
  wires.append('wire '+(f'[{w-1}:0] ' if w>1 else '')+n+';')
 def bind(mapping):return ',\n'.join(f'.{k}({val})' for k,val in mapping.items())
 v.write_text(header+',\n'+',\n'.join(overlay_ports)+');\n'+'\n'.join(wires)+
   '\nwire overlay_reset; wire hps_reset_n; wire hps_agent_reset;\n'+
   'atlas_hps_avalon_agent_pointer extended_mailbox();\n'+
   'atlas_overlay_hps_hps_0 #(.F2S_Width(2),.S2F_Width(2)) hps_0(\n'+bind(hps)+');\n'+
   'atlas_overlay_register_cdc overlay_ingress(\n'+bind(cdc)+');\n'+
   'atlas_overlay_hps_mm_interconnect_0 mm_interconnect_0(\n'+bind(inter)+');\n'+
   'altera_reset_controller #(.NUM_RESET_INPUTS(2),.OUTPUT_RESET_SYNC_EDGES("deassert"),.SYNC_DEPTH(2)) rst_controller_overlay(\n'+
   '.clk(clk_clk),.reset_in0(~reset_reset_n),.reset_in1(~hps_reset_n),.reset_out(overlay_reset),.reset_in2(1\'b0));\n'+
   'altera_reset_controller #(.NUM_RESET_INPUTS(1),.OUTPUT_RESET_SYNC_EDGES("deassert"),.SYNC_DEPTH(2)) rst_controller_agent(\n'+
   '.clk(clk_clk),.reset_in0(~hps_reset_n),.reset_out(hps_agent_reset));\nendmodule\n')
 refs=[]
 for f in root.glob('ip/**/*.sv'):
  shutil.copyfile(f,sub/f.name);refs.append('set_global_assignment -name SYSTEMVERILOG_FILE [file join $::quartus(qip_path) "submodules/'+f.name+'"]')
 refs.append('set_global_assignment -name VERILOG_FILE [file join $::quartus(qip_path) "'+MODULE+'.v"]')
 # Real Standard 25.1 R2 emits each vendor sequencer pre-source once
 # as HPS_ISW_FILE and once as MISC_FILE. Both are legitimate references.
 vendor=sub/'sequencer';vendor.mkdir();(vendor/'example.pre.c').write_text('/* synthetic pre-source */')
 refs.append('set_instance_assignment -name HPS_ISW_FILE [file join $::quartus(qip_path) "submodules/sequencer/example.pre.c"]')
 refs.append('set_global_assignment -name MISC_FILE [file join $::quartus(qip_path) "submodules/sequencer/example.pre.c"]')

 (gen/(MODULE+'.qip')).write_text('\n'.join(refs)+'\n')
 return m,v,gen
def main():
 with tempfile.TemporaryDirectory() as td:
  root=Path(td)/'qsys';m,v,gen=make(root)
  good=review_files(root)
  assert good['status']=='overlay_generated_review_only' and good['physical_access_allowed'] is False
  assert good['relative_offset_bytes']==OFFSET and good['span_bytes']==256 and good['mailbox_abi']=='1.1'
  assert good['generated_reset_sources']==['clk_0.clk_reset','hps_0_bridges.h2f_reset']
  assert len(good['custom_source_sha256'])==6
  assert 'candidate_physical_base' not in good and good['existing_mailbox_span_bytes']==128
  assert good['generated_axi_completion_proven'] is False and good['upstream_drained_proven'] is False
  mc=m.read_bytes();vc=v.read_bytes();qip=gen/(MODULE+'.qip');qc=qip.read_bytes()
  # Each mutation runs the real validator against the same good fixture.
  cases=0
  def reject(msg):
   nonlocal cases
   try:review_files(root)
   except (ValueError,OSError) as e:
    assert str(e),msg;cases+=1
   else:raise AssertionError('unsafe generated fixture accepted: '+msg)
  def mutate_meta(fn,label):
   r=ET.fromstring(mc);fn(r);m.write_bytes(ET.tostring(r));reject(label);m.write_bytes(mc)
  def target(r):return interface(r,INSTANCE,'slave')
  def entry(r,idx=0):return next(b for b in interface(r,*MAPS[idx]).findall('memoryBlock') if b.findtext('name')==ENDPOINT)
  def set_param(r,k,val):target(r).find(f'parameter[@name="{k}"]/value').text=str(val)
  # Actual Standard 25.1 SOPCINFO omits this default-zero property.
  r=ET.fromstring(mc);target(r).remove(target(r).find('parameter[@name="waitrequestAllowance"]'));m.write_bytes(ET.tostring(r))
  assert review_files(root)['physical_access_allowed'] is False
  m.write_bytes(mc)

  for k,val in [('addressUnits','SYMBOLS'),('addressSpan',32),('maximumPendingReadTransactions',1),('maximumPendingWriteTransactions',1),('readLatency',1),('waitrequestAllowance',1),('isBigEndian','true'),('associatedClock','device_clock'),('associatedReset','wrong')]:
   mutate_meta(lambda r,k=k,val=val:set_param(r,k,val),k)
  mutate_meta(lambda r:target(r).find('port[role="address"]/width').__setattr__('text','8'),'address width')
  mutate_meta(lambda r:port(target(r),'readdatavalid','Output',1),'pipelined port')
  mutate_meta(lambda r:entry(r).find('span').__setattr__('text','128'),'span')
  mutate_meta(lambda r:entry(r,2).find('baseAddress').__setattr__('text','0x40000'),'ARM untranslated address')
  mutate_meta(lambda r:block(interface(r,'mm_bridge_0','m0'),ENDPOINT,OFFSET,SPAN),'aliased master')
  mutate_meta(lambda r:block(interface(r,'hps_0','h2f_lw_axi_master'),'collision.s',OFFSET+64,32),'collision')
  mutate_meta(lambda r:interface(r,*MAPS[0]).append(copy.deepcopy(entry(r))),'duplicate map')
  mutate_meta(lambda r:next(c for c in r.findall('connection') if c.get('end')==ENDPOINT).set('start','mm_bridge_0.m0'),'wrong route')
  mutate_meta(lambda r:next(c for c in r.findall('connection') if c.get('end')==ENDPOINT).find('parameter/value').__setattr__('text','0x80000'),'connection base')
  mutate_meta(lambda r:r.remove(next(c for c in r.findall('connection') if c.get('end')==INSTANCE+'.reset_sink' and c.get('start')=='hps_0_bridges.h2f_reset')),'missing HPS reset')
  mutate_meta(lambda r:ET.SubElement(r,'connection',kind='reset',start='other.reset',end=INSTANCE+'.reset_sink'),'extra reset')
  mutate_meta(lambda r:next(c for c in r.findall('connection') if c.get('end')==INSTANCE+'.clock_sink').set('start','other.clk'),'wrong clock')
  mutate_meta(lambda r:interface(r,INSTANCE,'supervisor').find('port/direction').__setattr__('text','Output'),'wrong supervisor direction')
  mutate_meta(lambda r:ET.SubElement(r,'connection',kind='conduit',start='button_pio.export',end=INSTANCE+'.supervisor'),'bus-derived grant')
  mutate_meta(lambda r:ET.SubElement(r,'module',name='shadow_ingress',kind='atlas_overlay_register_cdc'),'duplicate component')
  mutate_meta(lambda r:interface(r,'hps_0','h2f_lw_axi_master').find('port[role="awaddr"]/width').__setattr__('text','20'),'HPS AXI width changed')
  mutate_meta(lambda r:next(c for c in r.findall('connection') if c.get('end')=='hps_0_bridges.h2f_lw_axi_clock').set('start','other.clk'),'HPS LW clock changed')
  mutate_meta(lambda r:interface(r,INSTANCE,'device_link').find('parameter[@name="associatedClock"]/value').__setattr__('text','clock_sink'),'device clock metadata mismatch')

  for old,new,label in [
    ('input wire overlay_supervisor_lease_request','output wire overlay_supervisor_lease_request','supervisor direction'),
    ('.lease_request(overlay_supervisor_lease_request)',".lease_request(1'b1)",'untrusted constant grant'),
    ('.d_clk(overlay_device_clk_clk)','.d_clk(clk_clk)','wrong device clock'),
    ('.h_clk(clk_clk)','.h_clk(overlay_device_clk_clk)','wrong host clock'),
    ('.reset(overlay_reset)',".reset(1'b0)",'reset tied off'),
    ('.reset_in1(~hps_reset_n)',".reset_in1(1'b0)",'missing reset physical wire'),
    ('.reset_in0(~reset_reset_n)','.reset_in0(reset_reset_n)','wrong reset polarity'),
    ('.SYNC_DEPTH(2)','.SYNC_DEPTH(1)','insufficient reset synchronization'),
    ('.OUTPUT_RESET_SYNC_EDGES("deassert")','.OUTPUT_RESET_SYNC_EDGES("none")','wrong reset sync'),
    ('.overlay_ingress_reset_sink_reset_bridge_in_reset_reset(overlay_reset)',".overlay_ingress_reset_sink_reset_bridge_in_reset_reset(1'b0)",'fabric reset mismatch'),
    ('.h_avs_read(mm_interconnect_0_overlay_ingress_slave_read)',".h_avs_read(1'b0)",'unbound held read'),
    ('.overlay_ingress_slave_waitrequest(mm_interconnect_0_overlay_ingress_slave_waitrequest)',".overlay_ingress_slave_waitrequest(1'b0)",'fabric hidden waitrequest'),
    ('.hps_0_h2f_lw_axi_master_awaddr(hps_0_h2f_lw_axi_master_awaddr)',".hps_0_h2f_lw_axi_master_awaddr(21'b0)",'fabric AXI address alias'),
    ('.h2f_lw_AWADDR(hps_0_h2f_lw_axi_master_awaddr)',".h2f_lw_AWADDR(21'b0)",'HPS AXI output disconnected'),
    ('.h2f_rst_n(hps_reset_n)',".h2f_rst_n(1'b1)",'HPS reset disconnected'),
    ('.hps_0_h2f_lw_axi_master_agent_clk_reset_reset_bridge_in_reset_reset(hps_agent_reset)',".hps_0_h2f_lw_axi_master_agent_clk_reset_reset_bridge_in_reset_reset(1'b0)",'HPS agent reset disconnected'),
    ('.d_avs_readdata(overlay_device_readdata)',".d_avs_readdata(32'b0)",'target reply replaced'),
    ('output wire [5:0] overlay_device_address','output wire [4:0] overlay_device_address','target port width')
  ]:
   assert old.encode() in vc,label
   v.write_bytes(vc.replace(old.encode(),new.encode(),1));reject(label);v.write_bytes(vc)
  # QIP identity, path confinement and source pin.
  sub=gen/'submodules'/'atlas_overlay_register_cdc.sv';old=sub.read_bytes();sub.write_bytes(b'changed');reject('stale generated CDC');sub.write_bytes(old)
  source=root/'ip'/'atlas_overlay_register_cdc'/'atlas_overlay_register_cdc.sv';old=source.read_bytes();source.write_bytes(b'changed');reject('changed canonical source');source.write_bytes(old)
  qip.write_bytes(qc.replace(b'submodules/atlas_ne2000_cdc_mailbox.sv',b'../../../../etc/passwd'));reject('escaping QIP');qip.write_bytes(qc)
  qip.write_bytes(qc+b'\nset_global_assignment -name SYSTEMVERILOG_FILE [file join $::quartus(qip_path) "submodules/atlas_overlay_register_cdc.sv"]\n');reject('duplicate QIP');qip.write_bytes(qc)
  qip.write_bytes(qc+b'\nset_global_assignment -name MISC_FILE [file join $::quartus(qip_path) "submodules/sequencer/example.pre.c"]\n');reject('unexpected third vendor QIP reference');qip.write_bytes(qc)

  qip.write_bytes(qc.replace(b'submodules/atlas_overlay_register_cdc.sv',b'submodules/atlas_hps_ddr_guard.sv'));reject('missing CDC QIP reference');qip.write_bytes(qc)
  qsys=root/(MODULE+'.qsys');qs=qsys.read_bytes();qsys.write_bytes(qs+b'<!-- altered -->');reject('changed Qsys source');qsys.write_bytes(qs)
  link=gen/'unexpected-link';link.symlink_to(root/(MODULE+'.qsys'));reject('generated symlink');link.unlink()
  assert review_files(root)['physical_access_allowed'] is False
  print(f'PASS synthetic generated overlay review, {cases} independent defects rejected; no hardware evidence')
if __name__=='__main__':main()
