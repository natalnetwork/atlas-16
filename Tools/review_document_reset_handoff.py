#!/usr/bin/env python3
"""Static review of the generated ADW1 v2 reset graph and SDRAM handoff.

This is not a boot configuration, bridge operation, vendor-Tcl execution,
physical timing proof or evidence that the running HPS uses the handoff.
Reject unfamiliar generator serializations rather than guess their meaning.
"""
import argparse, json, re, sys, xml.etree.ElementTree as ET
from pathlib import Path
from review_full_file_qsys import review as full_review
from review_overlay_qsys_files import instances, one
from verify_extended_hps import require

MODULE='atlas_file_document_hps'
HPS='hps_0_h2f_reset_reset'
KEY='reset_reset_n'
R0='rst_controller_reset_out_reset'
R1='rst_controller_001_reset_out_reset'
R2='rst_controller_002_reset_out_reset'


def clean_hdl(text):
    return re.sub(r'/\*.*?\*/|//[^\n]*','',text,flags=re.S)


def instance(source,kind,name):
    return one([x for x in instances(source,kind) if x[0]==name],kind+'.'+name)


def ports(source,kind,name,wanted):
    _,_,observed=instance(source,kind,name)
    require(all(observed.get(k)==v for k,v in wanted.items()),'wrong reset/clock binding '+name)


def reset_topology(top_text):
    s=clean_hdl(top_text)
    entries=instances(s,'altera_reset_controller')
    require(len(entries)==3,'unexpected number of generated reset controllers')
    for suffix,inputs,output in [('',('~'+KEY,),R0),('_001',('~'+HPS,),R1),('_002',('~'+KEY,'~'+HPS),R2)]:
        name='rst_controller'+suffix
        _,params,binding=one([x for x in entries if x[0]==name],name)
        wanted={'NUM_RESET_INPUTS':str(len(inputs)),'OUTPUT_RESET_SYNC_EDGES':'"deassert"',
                'SYNC_DEPTH':'2','RESET_REQUEST_PRESENT':'0','RESET_REQ_WAIT_TIME':'1',
                'MIN_RST_ASSERTION_TIME':'3','RESET_REQ_EARLY_DSRT_TIME':'1','ADAPT_RESET_REQUEST':'0',
                **{f'USE_RESET_REQUEST_IN{i}':'0' for i in range(16)}}
        expected={'clk':'clk_clk','reset_out':output,'reset_req':'',
                  **{f'reset_in{i}':inputs[i] if i<len(inputs) else "1'b0" for i in range(16)},
                  **{f'reset_req_in{i}':"1'b0" for i in range(16)}}
        require(params==wanted and binding==expected,'unexpected reset controller parameters or bindings '+name)
    ports(s,MODULE+'_hps_0','hps_0',{'h2f_rst_n':HPS,'h2f_lw_axi_clk':'clk_clk','f2h_sdram0_clk':'clk_clk'})
    for name in ('file_admin_window','file_adw_window'):
        export='file_admin_reset' if name=='file_admin_window' else 'file_adw_reset'
        ports(s,'atlas_file_admin_window',name,{'h_clk':'clk_clk','reset':R2,'d_reset':export})
    ports(s,'atlas_file_hps_windows','file_windows',{'h_clk':'clk_clk','reset':R2})
    ports(s,'atlas_overlay_register_cdc','overlay_ingress',{'h_clk':'clk_clk','reset':R2,'d_clk':'overlay_device_clk_clk'})
    ports(s,'atlas_hps_ddr_guard','ddr_guard',{'clk':'clk_clk','port_rst':R1})
    ports(s,'atlas_hps_avalon_agent_pointer','extended_mailbox',{'clk':'clk_clk','rst':R0})
    ports(s,MODULE+'_mm_interconnect_0','mm_interconnect_0',{
        'clk_0_clk_clk':'clk_clk','hps_0_h2f_lw_axi_master_agent_clk_reset_reset_bridge_in_reset_reset':R1,
        'mm_bridge_0_reset_reset_bridge_in_reset_reset':R0,'overlay_ingress_reset_sink_reset_bridge_in_reset_reset':R2})
    ports(s,MODULE+'_mm_interconnect_1','mm_interconnect_1',{
        'clk_0_clk_clk':'clk_clk','mm_bridge_0_reset_reset_bridge_in_reset_reset':R0})
    # No extra use/driver, including an alias or extra reset fanout. The
    # counts pin this one known generator serialization, not arbitrary HDL.
    for n,count in ((HPS,4),(KEY,3),(R0,13),(R1,4),(R2,7),('file_admin_reset',2),('file_adw_reset',2)):
        require(len(re.findall(r'(?<!\.)\b'+n+r'\b',s))==count,'unexpected reset net use '+n)
    for n in ('file_admin_reset','file_adw_reset'):
        require(len(re.findall(r'\boutput\s+wire\s+'+n+r'\b',s))==1,'wrong reset export direction '+n)
    return {'controllers':3,'host_and_document_reset_independent':False,'service_reset_has_both_sources':True}


def parse_xml(data,root_name):
    require(len(data)<20_000_000 and b'<!DOCTYPE' not in data.upper() and b'<!ENTITY' not in data.upper(),'unsafe generated XML')
    root=ET.fromstring(data);require(root.tag==root_name,'wrong generated XML root');return root


def handoff(pre_xml,sopc_xml,primitive_text):
    root=parse_xml(pre_xml,'hps')
    expected={'F2H_AXI_SLAVE':{'used':'true'},'H2F_AXI_MASTER':{'used':'true'},'LWH2F_AXI_MASTER':{'used':'true'},
        'F2SDRAM_COMMAND_PORT_USED':{'value':'0x1'},'F2SDRAM_READ_PORT_USED':{'value':'0xF'},
        'F2SDRAM_WRITE_PORT_USED':{'value':'0xF'},'F2SDRAM_RESET_PORT_USED':{'value':'0x1FF'}}
    cfg=one(root.findall('fpga_interfaces'),'HPS handoff interfaces');got={}
    for child in cfg:
        require(child.tag=='config' and child.get('name') not in got,'unexpected/duplicate handoff declaration')
        got[child.get('name')]={k:v for k,v in child.attrib.items() if k!='name'}
    require(got==expected,'wrong generated HPS handoff interface/mask')
    meta=parse_xml(sopc_xml,'EnsembleReport')
    hps=one(meta.findall(".//module[@name='hps_0']"),'generated HPS component')
    require(hps.get('kind')=='altera_hps','wrong generated HPS component kind')
    params={'F2SDRAM_Name_DERIVED':'f2h_sdram0','F2SDRAM_Type':'Avalon-MM Bidirectional','F2SDRAM_Width':'256',
        'F2SDRAM_Width_Last_Size':'1','F2SDRAM_CMD_PORT_USED':'0x1','F2SDRAM_WR_PORT_USED':'0xF',
        'F2SDRAM_RD_PORT_USED':'0xF','F2SDRAM_RST_PORT_USED':'0x1FF'}
    actual={}
    for p in hps.findall('parameter'):
        if p.get('name','').startswith('F2SDRAM'):
            require(p.get('name') not in actual,'duplicate SDRAM metadata');actual[p.get('name')]=p.findtext('value')
    require(actual==params,'generated SDRAM metadata / handoff mismatch')
    s=clean_hdl(primitive_text)
    _,par,b=one(instances(s,'cyclonev_hps_interface_fpga2sdram'),'hard SDRAM port')
    wanted={'cmd_data_0':"{18'b000000000000000000,f2h_sdram0_BURSTCOUNT[7:0],5'b00000,f2h_sdram0_ADDRESS[26:0],intermediate[11:11],intermediate[6:6]}",
        'cfg_port_width':"{12'b000000000011}",'cfg_cport_type':"{12'b000000000011}",
        'cfg_rfifo_cport_map':"{16'b0000000000000000}",'cfg_cport_wfifo_map':"{18'b000000000000000000}",
        'cfg_cport_rfifo_map':"{18'b000000000000000000}",'cfg_wfifo_cport_map':"{16'b0000000000000000}",
        'cfg_axi_mm_select':"{6'b000000}",'cmd_port_clk_0':'{intermediate[14:14]}',
        'cmd_ready_0':'{intermediate[1:1]}','cmd_valid_0':'{intermediate[12:12]}',
        'rd_valid_3':'{f2h_sdram0_READDATAVALID[0:0]}','wrack_ready_0':"{1'b1}"}
    for i in range(4):
        lo=64*i;hi=lo+63;blo=8*i;bhi=blo+7
        wanted[f'rd_data_{i}']=f'{{f2h_sdram0_READDATA[{hi}:{lo}]}}'
        wanted[f'wr_data_{i}']=f"{{2'b00,f2h_sdram0_BYTEENABLE[{bhi}:{blo}],16'b0000000000000000,f2h_sdram0_WRITEDATA[{hi}:{lo}]}}"
        wanted[f'rd_clk_{i}']=f'{{intermediate[{2+i}:{2+i}]}}'
        wanted[f'wr_clk_{i}']=f'{{intermediate[{7+i}:{7+i}]}}'
        wanted[f'rd_ready_{i}']="{1'b1}"
    require(not par and b==wanted,'unexpected hard SDRAM lane/clock/configuration binding')
    # All nine clock connections trace to the same explicitly named
    # interface clock, with no arbitrary expression or second assignment.
    assignments={f'intermediate[{i}:{i}]':'intermediate[13:13]' for i in (2,3,4,5,7,8,9,10,14)}
    assignments.update({'intermediate[0:0]':'~intermediate[1:1]',
        'intermediate[12:12]':'intermediate[6:6]|intermediate[11:11]',
        'intermediate[6:6]':'f2h_sdram0_READ[0:0]','intermediate[11:11]':'f2h_sdram0_WRITE[0:0]',
        'intermediate[13:13]':'f2h_sdram0_clk[0:0]','f2h_sdram0_WAITREQUEST[0:0]':'intermediate[0:0]'})
    actual_assign={}
    for lhs,rhs in re.findall(r'\bassign\s+([^=;]+)=([^;]+);',s):
        lhs=re.sub(r'\s+','',lhs);rhs=re.sub(r'\s+','',rhs)
        if lhs.startswith(('intermediate','f2h_sdram0')):
            require(lhs not in actual_assign,'duplicate SDRAM interconnect assignment');actual_assign[lhs]=rhs
    require(actual_assign==assignments,'unexpected SDRAM interconnect assignment')
    return 0x1ff


def review(root):
    base=full_review(root,document=True)
    gen=root/MODULE/'synthesis';sub=gen/'submodules'
    for rel in ('hps.pre.xml',MODULE+'_hps_0_fpga_interfaces.sv'):
        require((sub/rel).relative_to(root).as_posix() in base['referenced_file_sha256'],'unreferenced handoff input')
    topology=reset_topology((gen/(MODULE+'.v')).read_text())
    mask=handoff((sub/'hps.pre.xml').read_bytes(),(root/(MODULE+'.sopcinfo')).read_bytes(),
                 (sub/(MODULE+'_hps_0_fpga_interfaces.sv')).read_text())
    return {'status':'generated_document_reset_handoff_review_only',**topology,
        'generated_reset_port_mask':mask,'generated_files_reviewed':len(base['referenced_file_sha256']),
        'runtime_handoff_verified':False,'physical_access_allowed':False,'all_master_drain_proven':False,
        'generated_constraints_review_required':True,'vendor_tcl_executed':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args()
    try:print(json.dumps(review(a.root),indent=2,sort_keys=True))
    except (ValueError,OSError,ET.ParseError) as e:sys.exit('FAIL: '+str(e))
