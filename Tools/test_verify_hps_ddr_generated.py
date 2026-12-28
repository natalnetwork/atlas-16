#!/usr/bin/env python3
"""Synthetic derivative of real Stage A schema: not actual generated HDL."""
from pathlib import Path
import tempfile,xml.etree.ElementTree as ET,subprocess,sys,json
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'Hardware/stage_a/hack_hps_sys.sopcinfo'
VERIFY=ROOT/'Tools/verify_hps_ddr_generated.py'
# Independent expected port list; no dependency on validator constants.
MASTER={'address':('Output',27),'burstcount':('Output',8),'read':('Output',1),'write':('Output',1),'writedata':('Output',256),'byteenable':('Output',32),'waitrequest':('Input',1),'readdata':('Input',256),'readdatavalid':('Input',1)}
CONTROL={'hps_ready':('input',1),'cfg_verified':('input',1),'enable_request':('input',1),'quiesce_request':('input',1),'cfg_base_line':('input',27),'enabled':('output',1),'quiescent':('output',1),'config_rejected':('output',1),'port_reset_active':('output',1),'req_valid':('input',1),'req_write':('input',1),'req_addr':('input',26),'req_wdata':('input',16),'req_len':('input',6),'req_ready':('output',1),'rsp_valid':('output',1),'rsp_error':('output',1),'rsp_last':('output',1),'rsp_data':('output',16),'rsp_ready':('input',1)}
MAIL={'clk_clk':('input',1),'reset_reset_n':('input',1),'mailbox_ctrl_mailbox_addr':('output',5),'mailbox_ctrl_mailbox_wdata':('output',32),'mailbox_ctrl_mailbox_read':('output',1),'mailbox_ctrl_mailbox_write':('output',1),'mailbox_ctrl_mailbox_rdata':('input',32),'mailbox_ctrl_protocol_fault':('output',1)}

def fixture(metadata,hdl,defect):
    p=ET.parse(BASE).getroot();p.set('name','atlas_ddr_hps');p.set('kind','atlas_ddr_hps')
    debug={m.get('name') for m in p.findall('module') if m.get('kind')=='altera_jtag_avalon_master'}
    for m in p.findall('module'):
        if m.get('name') in debug:p.remove(m)
        elif m.get('name')=='rom_loader':m.set('name','extended_mailbox');m.set('kind','atlas_hps_avalon_agent')
    for c in p.findall('connection'):
        if any(c.get(k,'').split('.')[0] in debug for k in ('start','end')):p.remove(c)
    for block in p.findall('.//memoryBlock'):
        if block.findtext('name')=='rom_loader.slave':
            block.find('name').text='extended_mailbox.slave';block.find('baseAddress').text=str(int(block.findtext('baseAddress'),0)+0x1000);block.find('span').text='128'
    g=ET.SubElement(p,'module',name='ddr_guard',kind='atlas_hps_ddr_guard')
    master=ET.SubElement(g,'interface',name='ddr_master',kind='avalon_master')
    for name,val in [('addressUnits','WORDS'),('burstcountUnits','WORDS'),('associatedClock','clock_sink'),('associatedReset','reset_sink')]:ET.SubElement(ET.SubElement(master,'parameter',name=name),'value').text=val
    for role,(direction,width) in MASTER.items():
        x=ET.SubElement(master,'port');ET.SubElement(x,'role').text=role;ET.SubElement(x,'direction').text=direction;ET.SubElement(x,'width').text=str(width)
    block=ET.SubElement(master,'memoryBlock');ET.SubElement(block,'name').text='hps_0_bridges.f2h_sdram0_data';ET.SubElement(block,'baseAddress').text='0';ET.SubElement(block,'span').text='4294967296'
    def conn(kind,start,end):return ET.SubElement(p,'connection',kind=kind,start=start,end=end)
    c=conn('avalon','ddr_guard.ddr_master','hps_0_bridges.f2h_sdram0_data');ET.SubElement(ET.SubElement(c,'parameter',name='baseAddress'),'value').text='0x0000'
    clock=conn('clock','clk_0.clk','ddr_guard.clock_sink');reset=conn('reset','hps_0_bridges.h2f_reset','ddr_guard.reset_sink')
    decls=dict(MAIL,**{'ddr_ctrl_'+k:v for k,v in CONTROL.items()})
    if defect=='debug':ET.SubElement(p,'module',name='raw',kind='altera_jtag_avalon_master')
    if defect=='second_master':conn('avalon','raw.master','hps_0_bridges.f2h_sdram0_data')
    if defect=='indirect':conn('avalon','raw.master','hps_0_bridges.f2h_axi_slave')
    if defect=='clock':clock.set('start','other.clk')
    if defect=='reset':reset.set('start','clk_0.clk_reset')
    if defect=='master_width':master.find('port/width').text='26'
    if defect=='units':master.find('parameter[@name="addressUnits"]/value').text='SYMBOLS'
    if defect=='base':block.find('baseAddress').text='32'
    if defect=='source_base':c.find('parameter/value').text='0x20'
    if defect=='slave_width':p.find('module[@name="hps_0_bridges"]/interface[@name="f2h_sdram0_data"]/port[role="readdata"]/width').text='128'
    if defect=='out_width':decls['ddr_ctrl_cfg_base_line']=('input',26)
    if defect=='out_direction':decls['ddr_ctrl_rsp_valid']=('input',1)
    if defect=='raw_export':decls['f2h_sdram0_data_address']=('input',27)
    if defect=='extra_control':decls['ddr_ctrl_av_address']=('output',27)
    if defect=='wrong_module':p.set('name','atlas_extended_hps')
    ET.ElementTree(p).write(metadata,encoding='utf-8')
    hdl.write_text('module atlas_ddr_hps(\n'+',\n'.join(f'{d} wire '+(f'[{w-1}:0] ' if w>1 else '')+k for k,(d,w) in decls.items())+'\n); endmodule\n')

def main():
    defects=[None,'debug','second_master','indirect','clock','reset','master_width','units','base','source_base','slave_width','out_width','out_direction','raw_export','extra_control','wrong_module']
    with tempfile.TemporaryDirectory() as d:
        m=Path(d)/'f.sopcinfo';v=Path(d)/'f.v'
        for defect in defects:
            fixture(m,v,defect);r=subprocess.run([sys.executable,str(VERIFY),str(m),str(v)],capture_output=True,text=True)
            assert (r.returncode==0)==(defect is None),(defect,r.stdout,r.stderr)
            if defect is None:assert json.loads(r.stdout)['physical_access_allowed'] is False
            else:assert 'FAIL' in r.stderr,(defect,r.stderr)
        # Explicit pointer version is not accepted as legacy, nor vice versa.
        fixture(m,v,None)
        root=ET.parse(m);root.getroot().find("module[@name='extended_mailbox']").set("kind","atlas_hps_avalon_agent_pointer")
        root.write(m,encoding="utf-8")
        legacy=subprocess.run([sys.executable,str(VERIFY),str(m),str(v)],capture_output=True,text=True)
        missing=subprocess.run([sys.executable,str(VERIFY),str(m),str(v),"--native-pointer"],capture_output=True,text=True)
        assert legacy.returncode and missing.returncode and "not instantiated" in missing.stderr
        v.write_text(v.read_text().replace("endmodule","atlas_hps_avalon_agent_pointer extended_mailbox(); endmodule"))
        result=subprocess.run([sys.executable,str(VERIFY),str(m),str(v),"--native-pointer"],capture_output=True,text=True)
        assert result.returncode==0 and json.loads(result.stdout)["mailbox_abi"]=="1.1"
        assert json.loads(result.stdout)["physical_access_allowed"] is False
    print(f'PASS protected generated metadata review {len(defects)} synthetic cases')
if __name__=='__main__':main()
